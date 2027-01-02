"""Business logic for supervisor requests and the unified approval panel.

Handles FYP and Research supervisor requests, plus one list of waiting items
for HOD and instructor accounts across all three request types:
- Student Invoice applications
- FYP supervisor requests
- Research supervisor requests
"""

import json
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Tuple
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.invoices import (
    Application,
    ApplicationToken,
    Instructor,
    SupervisorRequest,
    SupervisorRequestToken,
    utc_now,
)
from app.models.research import Notification, Project, User
from app.schemas.approvals import (
    ApprovalCountsOut,
    ApprovalItemOut,
    DirectoryEntryOut,
    SupervisorOptionsOut,
    SupervisorRequestOut,
)
from app.schemas.invoices import ActionInfoOut, ActionResponse
from app.services import invoice_service


logger = logging.getLogger("academia_iq")

TYPE_INVOICE = "invoice"
TYPE_FYP = "fyp_supervisor"
TYPE_RESEARCH = "research_supervisor"
REQUEST_TYPE_LABELS = {
    TYPE_INVOICE: "Student Invoice",
    TYPE_FYP: "FYP supervisor",
    TYPE_RESEARCH: "Research supervisor",
}
SUPERVISOR_TYPES = (TYPE_FYP, TYPE_RESEARCH)

FYP_ROLE_SUPERVISOR = "supervisor"
FYP_ROLE_CO_SUPERVISOR = "co_supervisor"


def _normalize_fyp_role_token(token: str) -> Optional[str]:
    """Map one whole role token to 'supervisor', 'co_supervisor', or 'both'."""
    value = (token or "").strip().lower()
    if not value:
        return None
    value = re.sub(r"[\s\-]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    if value in ("supervisor", "supervisors"):
        return FYP_ROLE_SUPERVISOR
    if value in ("co_supervisor", "cosupervisor", "co_supervisors"):
        return FYP_ROLE_CO_SUPERVISOR
    if value in (
        "both",
        "all",
        "supervisor_co_supervisor",
        "co_supervisor_supervisor",
        "supervisor_and_co_supervisor",
        "supervisor_co",
    ):
        return "both"
    return None


def fyp_roles(value) -> set:
    """Return the FYP roles in a stored faculty role value.

    Accepts a single value, a combined text value (comma, slash, ampersand,
    plus, 'and', or 'both'), or a list (including a JSON list string). Whole
    role names only: 'supervisor' never matches 'co_supervisor'.
    """
    roles: set = set()
    if value is None:
        return roles
    if isinstance(value, (list, tuple, set)):
        for item in value:
            roles.update(fyp_roles(item))
        return roles
    text = str(value).strip()
    if not text:
        return roles
    if text.startswith("["):
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = None
        if isinstance(parsed, list):
            roles.update(fyp_roles(parsed))
            return roles
    for token in re.split(
        r"\s*(?:,|;|/|\||&|\+|\band\b)\s*", text, flags=re.IGNORECASE
    ):
        role = _normalize_fyp_role_token(token)
        if role == "both":
            roles.add(FYP_ROLE_SUPERVISOR)
            roles.add(FYP_ROLE_CO_SUPERVISOR)
        elif role is not None:
            roles.add(role)
    return roles

STATUS_PENDING_HOD = invoice_service.STATUS_PENDING_HOD
STATUS_PENDING_INSTRUCTOR = invoice_service.STATUS_PENDING_INSTRUCTOR
STATUS_APPROVED = invoice_service.STATUS_APPROVED
STATUS_REJECTED = invoice_service.STATUS_REJECTED

ROUTE_HOD_THEN_INSTRUCTOR = invoice_service.ROUTE_HOD_THEN_INSTRUCTOR
ROUTE_INSTRUCTOR_ONLY = invoice_service.ROUTE_INSTRUCTOR_ONLY


# ---------------------------------------------------------------------------
# Supervisor request tokens
# ---------------------------------------------------------------------------

def _new_request_token(db: Session, request_id: int, step: str) -> SupervisorRequestToken:
    token = SupervisorRequestToken(
        request_id=request_id,
        step=step,
        token=secrets.token_urlsafe(32),
        used=False,
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=settings.INVOICE_TOKEN_EXPIRE_HOURS),
    )
    db.add(token)
    return token


def _invalidate_request_tokens(
    db: Session, request_id: int, steps: Optional[List[str]] = None
) -> None:
    query = db.query(SupervisorRequestToken).filter(
        SupervisorRequestToken.request_id == request_id,
        SupervisorRequestToken.used == False,  # noqa: E712
    )
    if steps:
        query = query.filter(SupervisorRequestToken.step.in_(steps))
    query.update({"used": True})


def _resolve_request_token(
    db: Session, token_value: str
) -> Tuple[Optional[SupervisorRequestToken], Optional[SupervisorRequest], str]:
    record = (
        db.query(SupervisorRequestToken)
        .filter(SupervisorRequestToken.token == token_value)
        .first()
    )
    if record is None or record.step == "download":
        return None, None, "This action link is not valid."
    if record.used:
        return None, None, "This link has already been used."
    if invoice_service.as_utc(record.expires_at) < datetime.now(timezone.utc):
        record.used = True
        db.commit()
        return None, None, "This link has expired."
    request = db.get(SupervisorRequest, record.request_id)
    if request is None:
        return None, None, "This action link is not valid."
    expected = (
        STATUS_PENDING_HOD if record.step == "hod" else STATUS_PENDING_INSTRUCTOR
    )
    if request.status != expected:
        return (
            None,
            None,
            f"This link is no longer valid. The request is already {request.status}.",
        )
    return record, request, ""


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

def serialize_supervisor_request(db: Session, request: SupervisorRequest) -> SupervisorRequestOut:
    student = db.get(User, request.student_id) if request.student_id else None
    instructor = (
        db.get(Instructor, request.instructor_id) if request.instructor_id else None
    )
    hod = db.get(Instructor, request.hod_id) if request.hod_id else None
    co_supervisor = (
        db.get(Instructor, request.co_supervisor_id)
        if request.co_supervisor_id
        else None
    )
    project = db.get(Project, request.project_id) if getattr(request, "project_id", None) else None
    return SupervisorRequestOut(
        id=request.id,
        request_type=request.request_type,
        type_label=REQUEST_TYPE_LABELS.get(request.request_type, request.request_type),
        route=request.route,
        route_label=invoice_service.ROUTE_LABELS.get(request.route, request.route),
        project_id=project.id if project else None,
        project_title=project.title if project else None,
        project_domain=project.domain if project else None,
        project_abstract=(project.abstract[:300] + "..." if project and len(project.abstract) > 300 else (project.abstract if project else None)),
        instructor_id=instructor.id if instructor else None,
        instructor_name=instructor.name if instructor else None,
        instructor_email=instructor.email if instructor else None,
        instructor_type=instructor.instructor_type if instructor else None,
        co_supervisor_id=co_supervisor.id if co_supervisor else None,
        co_supervisor_name=co_supervisor.name if co_supervisor else None,
        co_supervisor_email=co_supervisor.email if co_supervisor else None,
        co_supervisor_type=co_supervisor.instructor_type if co_supervisor else None,
        file_name=request.file_name,
        hod_id=hod.id if hod else None,
        hod_name=hod.name if hod else None,
        hod_email=hod.email if hod else None,
        message=request.message,
        status=request.status,
        rejection_note=request.rejection_note,
        supervisor_approved=request.approved_by_instructor is not None,
        co_supervisor_approved=request.approved_by_co_supervisor is not None,
        student_name=student.full_name if student else None,
        student_email=student.email if student else None,
        created_at=request.created_at,
        updated_at=request.updated_at,
    )


def serialize_supervisor_item(db: Session, request: SupervisorRequest) -> ApprovalItemOut:
    data = serialize_supervisor_request(db, request)
    return ApprovalItemOut(
        request_type=data.request_type,
        type_label=data.type_label,
        id=request.id,
        route=data.route,
        route_label=data.route_label,
        student_name=data.student_name,
        student_email=data.student_email,
        project_id=data.project_id,
        project_title=data.project_title,
        hod_name=data.hod_name,
        hod_email=data.hod_email,
        instructor_name=data.instructor_name,
        instructor_email=data.instructor_email,
        instructor_type=data.instructor_type,
        co_supervisor_name=data.co_supervisor_name,
        co_supervisor_email=data.co_supervisor_email,
        co_supervisor_type=data.co_supervisor_type,
        message=request.message,
        status=request.status,
        rejection_note=request.rejection_note,
        file_name=data.file_name,
        has_file=bool(data.file_name),
        supervisor_approved=data.supervisor_approved,
        co_supervisor_approved=data.co_supervisor_approved,
        created_at=request.created_at,
        updated_at=request.updated_at,
    )


# ---------------------------------------------------------------------------
# Email for supervisor requests
# ---------------------------------------------------------------------------

def _request_file_path(request: SupervisorRequest) -> Optional[Path]:
    if not request.file_path:
        return None
    return invoice_service.UPLOAD_DIR / Path(request.file_path).name


def _request_file_size(request: SupervisorRequest) -> int:
    if request.file_size:
        return request.file_size
    path = _request_file_path(request)
    try:
        return path.stat().st_size if path is not None else 0
    except OSError:
        return 0


def _request_attachment(request: SupervisorRequest) -> Optional[dict]:
    if not request.file_name:
        return None
    path = _request_file_path(request)
    if path is None or not path.exists():
        return None
    content = path.read_bytes()
    if request.file_name.lower().endswith(".pdf"):
        return {
            "filename": request.file_name,
            "content": content,
            "maintype": "application",
            "subtype": "pdf",
        }
    return {
        "filename": request.file_name,
        "content": content,
        "maintype": "application",
        "subtype": "vnd.openxmlformats-officedocument.wordprocessingml.document",
    }


def _send_supervisor_email(
    db: Session,
    request: SupervisorRequest,
    recipient: Instructor,
    student: User,
    token: str,
    step: str,
    approved_by_hod: bool = False,
) -> None:
    approve_url = invoice_service.build_action_url(token, "approve")
    reject_url = invoice_service.build_action_url(token, "reject")
    hours = settings.INVOICE_TOKEN_EXPIRE_HOURS
    type_label = REQUEST_TYPE_LABELS.get(request.request_type, request.request_type)
    route_label = invoice_service.ROUTE_LABELS.get(request.route, request.route)
    student_line = f"{student.full_name} ({student.email})"
    if not invoice_service.has_email(recipient):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=invoice_service.FACULTY_NO_EMAIL_MESSAGE,
        )
    supervisor = (
        db.get(Instructor, request.instructor_id) if request.instructor_id else None
    )
    co_supervisor = (
        db.get(Instructor, request.co_supervisor_id)
        if request.co_supervisor_id
        else None
    )

    # Attach the uploaded file when it is 10 MB or smaller. Larger files get a
    # single-use download link, same as Student Invoice emails.
    attachments: List[dict] = []
    attachment_lines: List[str] = []
    attachment_status = ""
    if request.file_name:
        if _request_file_size(request) > invoice_service.MAX_ATTACH_BYTES:
            download_token = _new_request_token(db, request.id, "download")
            base = (
                settings.FRONTEND_URL.strip().rstrip("/")
                or "http://localhost:5173"
            )
            download_url = (
                f"{base}/api/v1/fyp-supervisor-requests/download/{download_token.token}"
            )
            size_mb = round(_request_file_size(request) / (1024 * 1024), 1)
            attachment_lines.append(
                f"The uploaded file is larger than 10 MB ({size_mb} MB). "
                "It is not attached to this email. Download it with this secure "
                f"single-use link (valid for {hours} hours): {download_url}"
            )
            attachment_status = f"Download link: {download_url}"
        else:
            attachment = _request_attachment(request)
            if attachment is not None:
                attachments.append(attachment)
                attachment_lines.append(
                    f"The uploaded file is attached: {request.file_name}"
                )
                attachment_status = f"Attached: {request.file_name}"
            else:
                attachment_status = "File not found on the server."

    recipient_role = ""
    if step == "supervisor":
        recipient_role = "Supervisor"
    elif step == "co_supervisor":
        recipient_role = "Co-supervisor"

    info_rows: List[Tuple[str, str]] = [
        ("Student", student_line),
        ("Request type", type_label),
        ("Route", route_label),
    ]
    if supervisor is not None:
        info_rows.append(("Supervisor", supervisor.name))
    if co_supervisor is not None:
        info_rows.append(("Co-supervisor", co_supervisor.name))
    if recipient_role:
        info_rows.append(("Your role", recipient_role))
    if attachment_status:
        info_rows.append(("Attachment", attachment_status))

    if step == "hod":
        subject = f"{type_label} request: approval needed from {student.full_name}"
        header = f"{student_line} sent a {type_label} request that needs HOD approval."
        action_hint = "Approve to send the request to the supervisor. Reject needs a short note."
    elif step in ("supervisor", "co_supervisor"):
        other = co_supervisor if step == "supervisor" else supervisor
        subject = f"{type_label} request: approval needed from {student.full_name}"
        header = (
            f"{student_line} sent a {type_label} request to "
            f"{(supervisor.name if supervisor else 'the supervisor')} (Supervisor) and "
            f"{(co_supervisor.name if co_supervisor else 'the co-supervisor')} "
            f"(Co-supervisor). This needs your approval as {recipient_role}."
        )
        if other is not None and other.name:
            other_role = "Co-supervisor" if step == "supervisor" else "Supervisor"
            header += f" The other approver is {other.name} ({other_role})."
        action_hint = (
            "Approve to confirm your part. The request is approved when the "
            "supervisor and the co-supervisor both approve. Reject needs a short note."
        )
    elif approved_by_hod:
        subject = f"{type_label} request: HOD approved request from {student.full_name}"
        header = f"The HOD approved the {type_label} request from {student_line}."
        action_hint = "Approve to finish this request. Reject needs a short note."
    else:
        subject = f"{type_label} request: approval needed from {student.full_name}"
        header = (
            f"{student_line} sent a {type_label} request "
            "that needs supervisor approval."
        )
        action_hint = "Approve to finish this request. Reject needs a short note."

    body_lines = [
        f"Dear {recipient.name},",
        "",
        header,
        "",
        f"Student\t{student_line}",
        f"Request type\t{type_label}",
        f"Route\t{route_label}",
    ]
    if supervisor is not None:
        body_lines.append(f"Supervisor\t{supervisor.name}")
    if co_supervisor is not None:
        body_lines.append(f"Co-supervisor\t{co_supervisor.name}")
    if recipient_role:
        body_lines.append(f"Your role\t{recipient_role}")
    if attachment_status:
        body_lines.append(f"Attachment\t{attachment_status}")
    body_lines.extend(
        [
            "",
            *attachment_lines,
            "",
            "Open one of the links below to approve or reject this request.",
            f"Approve: {approve_url}",
            f"Reject: {reject_url}",
            "",
            action_hint,
            f"The link is valid for {hours} hours and works one time.",
        ]
    )
    html_body = invoice_service.build_email_html(
        intro_lines=[header],
        info_rows=info_rows,
        approve_url=approve_url,
        reject_url=reject_url,
        footer_lines=[
            *attachment_lines,
            action_hint,
            f"The link is valid for {hours} hours and works one time. "
            "Open the Reject button to add a short rejection note.",
        ],
    )
    invoice_service.send_email(
        recipient.email,
        subject,
        "\n".join(body_lines),
        approve_url=approve_url,
        reject_url=reject_url,
        html_body=html_body,
        attachments=attachments,
    )


def _send_student_request_status_email(
    db: Session,
    request: SupervisorRequest,
    kind: str,
    rejection_note: Optional[str] = None,
    rejected_by_id: Optional[int] = None,
    rejected_by_role: Optional[str] = None,
) -> None:
    """Email the student when a supervisor request is approved or rejected.

    This is best-effort, same as Student Invoice student emails. No URGENT
    subject prefix is used. kind is 'approved' or 'rejected'.
    """
    try:
        student = db.get(User, request.student_id) if request.student_id else None
        student_email = (student.email or "").strip() if student is not None else ""
        if not student_email:
            logger.warning(
                "Student status email (%s) skipped for supervisor request %s: no student email.",
                kind, request.id,
            )
            return
        type_label = REQUEST_TYPE_LABELS.get(
            request.request_type, request.request_type
        )
        route_label = invoice_service.ROUTE_LABELS.get(request.route, request.route)
        student_name = (student.full_name or "Student").strip()
        student_line = f"{student_name} ({student_email})"
        supervisor = (
            db.get(Instructor, request.instructor_id)
            if request.instructor_id
            else None
        )
        co_supervisor = (
            db.get(Instructor, request.co_supervisor_id)
            if request.co_supervisor_id
            else None
        )
        actor_text = ""
        if kind == "approved":
            subject = "AcademiaIQ: Your supervisor request was approved"
            if request.co_supervisor_id is not None:
                header = (
                    "The Supervisor and Co-supervisor approved the "
                    f"FYP supervisor request from {student_line}."
                )
            else:
                header = (
                    "The Supervisor approved the "
                    f"FYP supervisor request from {student_line}."
                )
        else:
            subject = "AcademiaIQ: Your supervisor request was rejected"
            role_label = (rejected_by_role or "").strip() or "Supervisor"
            actor = db.get(Instructor, rejected_by_id) if rejected_by_id else None
            actor_text = (
                f"{role_label}: {actor.name}"
                if actor is not None and actor.name
                else role_label
            )
            header = (
                f"The {role_label} rejected the FYP supervisor request from "
                f"{student_line}."
            )
        info_rows: List[Tuple[str, str]] = [
            ("Student", student_line),
            ("Request type", type_label),
            ("Route", route_label),
        ]
        body_lines = [
            f"Dear {student_name},",
            "",
            header,
            "",
            f"Student\t{student_line}",
            f"Request type\t{type_label}",
            f"Route\t{route_label}",
        ]
        if supervisor is not None:
            info_rows.append(("Supervisor", supervisor.name))
            body_lines.append(f"Supervisor\t{supervisor.name}")
        if co_supervisor is not None:
            info_rows.append(("Co-supervisor", co_supervisor.name))
            body_lines.append(f"Co-supervisor\t{co_supervisor.name}")
        if kind == "rejected":
            note_text = (
                rejection_note or request.rejection_note or ""
            ).strip() or "No reason was given."
            info_rows.append(("Rejected by", actor_text))
            info_rows.append(("Rejection note", note_text))
            body_lines.append(f"Rejected by\t{actor_text}")
            body_lines.append(f"Rejection note\t{note_text}")
        base = settings.FRONTEND_URL.strip().rstrip("/") or "http://localhost:5173"
        dashboard_url = f"{base}/fyp-supervisor-request"
        footer_line = (
            "Open the FYP Supervisor Request page in AcademiaIQ to see the full details."
        )
        body_lines.extend(["", footer_line, dashboard_url])
        html_body = invoice_service.build_email_html(
            intro_lines=[header],
            info_rows=info_rows,
            approve_url="",
            reject_url="",
            footer_lines=[footer_line, dashboard_url],
        )
        invoice_service.send_email(
            student_email,
            subject,
            "\n".join(body_lines),
            html_body=html_body,
        )
    except Exception:
        logger.exception(
            "Could not send the student status email (%s) for supervisor request %s",
            kind, request.id,
        )


# ---------------------------------------------------------------------------
# Student operations for supervisor requests
# ---------------------------------------------------------------------------

def get_supervisor_options(db: Session) -> SupervisorOptionsOut:
    # The FYP role stored on the faculty directory is the source of truth.
    # Supervisor list needs the Supervisor role; co-supervisor list needs the
    # Co-supervisor role. Whole role names only, so combined values and lists
    # work without one role matching the other.
    all_faculty = db.query(Instructor).order_by(Instructor.name.asc()).all()
    teachers = [
        item
        for item in all_faculty
        if FYP_ROLE_SUPERVISOR in fyp_roles(item.instructor_type)
    ]
    co_teachers = [
        item
        for item in all_faculty
        if FYP_ROLE_CO_SUPERVISOR in fyp_roles(item.instructor_type)
    ]
    hods = (
        db.query(Instructor)
        .filter(Instructor.role == "hod")
        .order_by(Instructor.name.asc())
        .all()
    )
    return SupervisorOptionsOut(
        instructors=[
            DirectoryEntryOut(
                id=item.id,
                name=item.name,
                email=item.email,
                instructor_type=item.instructor_type,
                designation=item.designation,
                area_of_interest=item.area_of_interest,
            )
            for item in teachers
        ],
        co_supervisors=[
            DirectoryEntryOut(
                id=item.id,
                name=item.name,
                email=item.email,
                instructor_type=item.instructor_type,
                designation=item.designation,
                area_of_interest=item.area_of_interest,
            )
            for item in co_teachers
        ],
        hods=[
            DirectoryEntryOut(
                id=item.id,
                name=item.name,
                email=item.email,
                designation=item.designation,
            )
            for item in hods
        ],
    )


def list_student_supervisor_requests(
    db: Session, current_user: User, request_type: Optional[str] = None
) -> List[SupervisorRequestOut]:
    invoice_service.ensure_student(current_user)
    query = db.query(SupervisorRequest).filter(
        SupervisorRequest.student_id == current_user.id
    )
    if request_type:
        if request_type not in SUPERVISOR_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Choose FYP supervisor or Research supervisor.",
            )
        query = query.filter(SupervisorRequest.request_type == request_type)
    rows = query.order_by(SupervisorRequest.created_at.desc()).all()
    return [serialize_supervisor_request(db, row) for row in rows]


def submit_supervisor_request(
    db: Session,
    current_user: User,
    request_type: Optional[str],
    route: Optional[str],
    instructor_id: Optional[int],
    co_supervisor_id: Optional[int],
    hod_id: Optional[int],
    message: Optional[str],
    filename: Optional[str] = None,
    content: Optional[bytes] = None,
    project_id: Optional[int] = None,
) -> SupervisorRequestOut:
    invoice_service.ensure_student(current_user)

    linked_project: Optional[Project] = None
    if project_id is not None:
        linked_project = (
            db.query(Project)
            .filter(Project.id == project_id, Project.user_id == current_user.id)
            .first()
        )
        if linked_project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected project not found.",
            )

    selected_type = (request_type or "").strip()
    if selected_type not in SUPERVISOR_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose FYP supervisor or Research supervisor.",
        )
    selected_route = (route or ROUTE_INSTRUCTOR_ONLY).strip().lower()
    if selected_route != ROUTE_INSTRUCTOR_ONLY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "FYP supervisor requests use the supervisor-only route only. "
                "The HOD route is not accepted."
            ),
        )
    # Student messages are no longer used. Old rows keep their text.
    clean_message = ""

    if not instructor_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a supervisor and a co-supervisor for the request.",
        )
    supervisor = db.get(Instructor, instructor_id)
    if (
        supervisor is None
        or FYP_ROLE_SUPERVISOR not in fyp_roles(supervisor.instructor_type)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Only faculty with the FYP role Supervisor can be selected for an "
                "FYP supervisor request."
            ),
        )

    if not co_supervisor_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a co-supervisor. Both a supervisor and a co-supervisor are required.",
        )
    co_supervisor = db.get(Instructor, co_supervisor_id)
    if (
        co_supervisor is None
        or FYP_ROLE_CO_SUPERVISOR
        not in fyp_roles(co_supervisor.instructor_type)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Only faculty with the FYP role Co-supervisor can be selected as a "
                "co-supervisor."
            ),
        )
    if co_supervisor.id == supervisor.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The supervisor and co-supervisor must be different people.",
        )

    if not invoice_service.has_email(supervisor):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=invoice_service.FACULTY_NO_EMAIL_MESSAGE,
        )
    if not invoice_service.has_email(co_supervisor):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=invoice_service.FACULTY_NO_EMAIL_MESSAGE,
        )

    # Prevent duplicate pending request to the same supervisor for the same project/type.
    dup_query = db.query(SupervisorRequest).filter(
        SupervisorRequest.student_id == current_user.id,
        SupervisorRequest.instructor_id == supervisor.id,
        SupervisorRequest.request_type == selected_type,
        SupervisorRequest.status.in_((STATUS_PENDING_HOD, STATUS_PENDING_INSTRUCTOR)),
    )
    if linked_project is not None:
        dup_query = dup_query.filter(SupervisorRequest.project_id == linked_project.id)
    if dup_query.first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a pending supervision request with this faculty member.",
        )

    # Optional uploaded file, validated and stored like Student Invoice files.
    safe_name: Optional[str] = None
    stored_path: Optional[Path] = None
    stored_rel_path: Optional[str] = None
    file_size: Optional[int] = None
    if content is not None and (filename or "").strip():
        safe_name = (filename or "").split("/")[-1].split("\\")[-1].strip()
        if not safe_name.lower().endswith(invoice_service.ALLOWED_EXTENSIONS):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only .docx and .pdf files are accepted.",
            )
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty.",
            )
        if len(content) > invoice_service.MAX_FILE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File exceeds the maximum allowed size of 25 MB.",
            )
        invoice_service.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        extension = ".pdf" if safe_name.lower().endswith(".pdf") else ".docx"
        stored_name = f"{uuid4().hex}{extension}"
        stored_path = invoice_service.UPLOAD_DIR / stored_name
        stored_path.write_bytes(content)
        stored_rel_path = f"uploads/{stored_name}"
        file_size = len(content)

    request = SupervisorRequest(
        student_id=current_user.id,
        project_id=linked_project.id if linked_project is not None else None,
        request_type=selected_type,
        route=ROUTE_INSTRUCTOR_ONLY,
        instructor_id=supervisor.id,
        co_supervisor_id=co_supervisor.id,
        hod_id=None,
        file_name=safe_name,
        file_path=stored_rel_path,
        file_size=file_size,
        message=clean_message,
        status=STATUS_PENDING_INSTRUCTOR,
    )
    db.add(request)
    try:
        db.flush()
        supervisor_token = _new_request_token(db, request.id, "supervisor")
        co_token = _new_request_token(db, request.id, "co_supervisor")
        db.flush()
        # Both emails go out together. If either fails, roll back the whole
        # request and both tokens so no half-sent request is left.
        _send_supervisor_email(
            db, request, supervisor, current_user, supervisor_token.token, "supervisor"
        )
        _send_supervisor_email(
            db, request, co_supervisor, current_user, co_token.token, "co_supervisor"
        )
        proj_suffix = f" for “{linked_project.title}”" if linked_project else ""
        for recipient in (supervisor, co_supervisor):
            if recipient and recipient.user_id:
                db.add(
                    Notification(
                        user_id=recipient.user_id,
                        title=f"New {REQUEST_TYPE_LABELS.get(selected_type, 'supervision')} request",
                        message=f"{current_user.full_name} sent a supervision request{proj_suffix}.",
                        category="supervision",
                        link="/faculty/requests",
                    )
                )
        db.commit()
        db.refresh(request)
        return serialize_supervisor_request(db, request)
    except HTTPException:
        db.rollback()
        if stored_path is not None:
            stored_path.unlink(missing_ok=True)
        raise
    except Exception:
        db.rollback()
        if stored_path is not None:
            stored_path.unlink(missing_ok=True)
        logger.exception("Could not send the supervisor request email")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email to the supervisor or co-supervisor. Check the SMTP settings and try again.",
        )


# ---------------------------------------------------------------------------
# Approval state transitions for supervisor requests
# ---------------------------------------------------------------------------

def _approve_request_at_hod(db: Session, request: SupervisorRequest) -> ActionResponse:
    instructor = (
        db.get(Instructor, request.instructor_id) if request.instructor_id else None
    )
    student = db.get(User, request.student_id)
    if instructor is None or student is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The supervisor or student for this request was not found.",
        )
    if not invoice_service.has_email(instructor):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=invoice_service.FACULTY_NO_EMAIL_MESSAGE,
        )
    _invalidate_request_tokens(db, request.id, ["hod"])
    next_token = _new_request_token(db, request.id, "teacher")
    request.status = STATUS_PENDING_INSTRUCTOR
    request.approved_by_hod = request.hod_id
    request.updated_at = utc_now()
    try:
        db.flush()
        _send_supervisor_email(
            db, request, instructor, student, next_token.token, "teacher",
            approved_by_hod=True,
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("Could not send the supervisor request email to the supervisor")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email to the supervisor. Check the SMTP settings and try again.",
        )
    return ActionResponse(
        message=f"Request approved and sent to {instructor.name} by email.",
        status=STATUS_PENDING_INSTRUCTOR,
    )


def _approve_request_at_instructor(
    db: Session, request: SupervisorRequest
) -> ActionResponse:
    """Legacy single-approver approval (old rows with no co-supervisor)."""
    _invalidate_request_tokens(db, request.id, ["teacher"])
    request.status = STATUS_APPROVED
    request.approved_by_instructor = request.instructor_id
    request.updated_at = utc_now()

    instructor = db.get(Instructor, request.instructor_id) if request.instructor_id else None
    co_sup = db.get(Instructor, request.co_supervisor_id) if request.co_supervisor_id else None
    linked_project = db.get(Project, request.project_id) if request.project_id else None

    if linked_project is not None:
        if instructor and instructor.user_id:
            linked_project.supervisor_id = instructor.user_id
        if co_sup and co_sup.user_id:
            linked_project.co_supervisor_id = co_sup.user_id
        if linked_project.review_status == "pending":
            linked_project.review_status = "in_review"
    elif instructor and instructor.user_id:
        # Also notify student cleanly; keep project linking explicit when project_id is provided.
        pass

    sup_name = instructor.name if instructor else "your supervisor"
    proj_hint = f" for “{linked_project.title}”" if linked_project else ""
    db.add(
        Notification(
            user_id=request.student_id,
            title="Supervision request accepted",
            message=f"{sup_name} accepted your {REQUEST_TYPE_LABELS.get(request.request_type, 'supervision')} request{proj_hint}.",
            category="supervision",
            link=f"/projects/{linked_project.id}" if linked_project else "/fyp-supervisor-request",
        )
    )
    if co_sup and co_sup.user_id:
        db.add(
            Notification(
                user_id=co_sup.user_id,
                title="Assigned as Co-supervisor",
                message=f"You have been assigned as co-supervisor{proj_hint}.",
                category="supervision",
                link="/faculty/students",
            )
        )
    db.commit()
    _send_student_request_status_email(db, request, "approved")
    return ActionResponse(
        message="Request approved. The student is now assigned to you and notified.",
        status=STATUS_APPROVED,
    )


def _approve_request_by_role(
    db: Session, request: SupervisorRequest, step: str
) -> ActionResponse:
    """Approve the supervisor or co-supervisor part of a dual request.

    The request is Approved only when both parts have approved. Each approval
    uses only its own token; the other token stays valid until used.
    """
    if step == "supervisor":
        request.approved_by_instructor = request.instructor_id
        pending_message = (
            "Your approval is saved. The request stays pending until the "
            "co-supervisor approves."
        )
    else:
        request.approved_by_co_supervisor = request.co_supervisor_id
        pending_message = (
            "Your approval is saved. The request stays pending until the "
            "supervisor approves."
        )
    request.updated_at = utc_now()
    both_approved = (
        request.approved_by_instructor is not None
        and request.approved_by_co_supervisor is not None
    )
    if both_approved:
        request.status = STATUS_APPROVED
        request.updated_at = utc_now()
        _invalidate_request_tokens(
            db, request.id, ["hod", "teacher", "supervisor", "co_supervisor"]
        )
        instructor = db.get(Instructor, request.instructor_id) if request.instructor_id else None
        co_sup = db.get(Instructor, request.co_supervisor_id) if request.co_supervisor_id else None
        linked_project = db.get(Project, request.project_id) if request.project_id else None
        if linked_project is not None:
            if instructor and instructor.user_id:
                linked_project.supervisor_id = instructor.user_id
            if co_sup and co_sup.user_id:
                linked_project.co_supervisor_id = co_sup.user_id
            if linked_project.review_status == "pending":
                linked_project.review_status = "in_review"
        sup_name = instructor.name if instructor else "your supervisor"
        proj_hint = f" for “{linked_project.title}”" if linked_project else ""
        db.add(
            Notification(
                user_id=request.student_id,
                title="Supervision request accepted",
                message=f"{sup_name} accepted your {REQUEST_TYPE_LABELS.get(request.request_type, 'supervision')} request{proj_hint}.",
                category="supervision",
                link=f"/projects/{linked_project.id}" if linked_project else "/fyp-supervisor-request",
            )
        )
        if co_sup and co_sup.user_id:
            db.add(
                Notification(
                    user_id=co_sup.user_id,
                    title="Assigned as Co-supervisor",
                    message=f"You have been assigned as co-supervisor{proj_hint}.",
                    category="supervision",
                    link="/faculty/students",
                )
            )
        db.commit()
        _send_student_request_status_email(db, request, "approved")
        return ActionResponse(
            message="Request approved. The student can now see the Approved status.",
            status=STATUS_APPROVED,
        )
    db.commit()
    return ActionResponse(
        message=pending_message,
        status=STATUS_PENDING_INSTRUCTOR,
    )


def _reject_supervisor_request(
    db: Session,
    request: SupervisorRequest,
    note: Optional[str],
    rejected_by_id: Optional[int] = None,
    rejected_by_role: Optional[str] = None,
) -> ActionResponse:
    clean_note = (note or "").strip()
    if not clean_note:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please write a short rejection note.",
        )
    request.status = STATUS_REJECTED
    request.rejection_note = clean_note[:500]
    request.rejected_by = rejected_by_id
    request.updated_at = utc_now()
    # Stop the other token too: any rejection rejects the whole request.
    _invalidate_request_tokens(
        db, request.id, ["hod", "teacher", "supervisor", "co_supervisor"]
    )
    rejector = db.get(Instructor, rejected_by_id) if rejected_by_id else None
    who = rejector.name if rejector else "Faculty"
    db.add(
        Notification(
            user_id=request.student_id,
            title="Supervision request declined",
            message=f"{who} declined your request: {clean_note[:180]}",
            category="supervision",
            link="/fyp-supervisor-request",
        )
    )
    db.commit()
    _send_student_request_status_email(
        db,
        request,
        "rejected",
        rejection_note=request.rejection_note,
        rejected_by_id=rejected_by_id,
        rejected_by_role=rejected_by_role,
    )
    return ActionResponse(
        message="Request rejected. The student can now see your note.",
        status=STATUS_REJECTED,
    )


def list_faculty_supervision_requests(
    db: Session, current_user: User, status_filter: str = ""
) -> List[SupervisorRequestOut]:
    """List incoming and historical supervision requests addressed to this faculty member."""
    instructor, _role = invoice_service.ensure_approver(db, current_user)
    query = db.query(SupervisorRequest).filter(
        or_(
            SupervisorRequest.instructor_id == instructor.id,
            SupervisorRequest.co_supervisor_id == instructor.id,
            SupervisorRequest.hod_id == instructor.id,
        )
    )
    sf = status_filter.strip().lower()
    if sf == "pending":
        query = query.filter(SupervisorRequest.status.in_((STATUS_PENDING_HOD, STATUS_PENDING_INSTRUCTOR)))
    elif sf == "approved":
        query = query.filter(SupervisorRequest.status == STATUS_APPROVED)
    elif sf == "rejected":
        query = query.filter(SupervisorRequest.status == STATUS_REJECTED)
    rows = query.order_by(SupervisorRequest.updated_at.desc()).all()
    return [serialize_supervisor_request(db, row) for row in rows]


# ---------------------------------------------------------------------------
# Logged-in approver operations for supervisor requests
# ---------------------------------------------------------------------------

def _get_request_for_type(
    db: Session, request_type: str, request_id: int
) -> SupervisorRequest:
    if request_type not in SUPERVISOR_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a valid request type.",
        )
    request = db.get(SupervisorRequest, request_id)
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Request not found."
        )
    if request.request_type != request_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This request is not of that type.",
        )
    return request


def _check_supervisor_stage(
    request: SupervisorRequest, instructor: Instructor, role: str
) -> str:
    """Verify the approver owns the current step.

    Returns 'hod', 'teacher' (legacy single approver), 'supervisor', or
    'co_supervisor'. The check uses the assignment, so a faculty member who
    is both HOD and supervisor can act in both roles.
    """
    if request.status == STATUS_PENDING_HOD:
        if request.hod_id != instructor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This request is not addressed to you.",
            )
        return "hod"
    if request.status == STATUS_PENDING_INSTRUCTOR:
        if request.instructor_id == instructor.id:
            if (
                request.co_supervisor_id is not None
                and request.approved_by_instructor is not None
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "You already approved this request. It is waiting for the "
                        "co-supervisor."
                    ),
                )
            if request.co_supervisor_id is not None:
                return "supervisor"
            return "teacher"
        if request.co_supervisor_id == instructor.id:
            if request.approved_by_co_supervisor is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "You already approved this request. It is waiting for the "
                        "supervisor."
                    ),
                )
            return "co_supervisor"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This request is not assigned to you.",
        )
    if (
        request.hod_id == instructor.id
        or request.instructor_id == instructor.id
        or request.co_supervisor_id == instructor.id
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This request is already {request.status}.",
        )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="This request is not addressed to you.",
    )


def approve_supervisor_request_as_user(
    db: Session, request_type: str, request_id: int, current_user: User
) -> ActionResponse:
    instructor, role = invoice_service.ensure_approver(db, current_user)
    request = _get_request_for_type(db, request_type, request_id)
    step = _check_supervisor_stage(request, instructor, role)
    if step == "hod":
        _invalidate_request_tokens(db, request.id, ["hod"])
        return _approve_request_at_hod(db, request)
    if step in ("supervisor", "co_supervisor"):
        _invalidate_request_tokens(db, request.id, [step])
        return _approve_request_by_role(db, request, step)
    return _approve_request_at_instructor(db, request)


def reject_supervisor_request_as_user(
    db: Session,
    request_type: str,
    request_id: int,
    current_user: User,
    note: Optional[str],
) -> ActionResponse:
    instructor, role = invoice_service.ensure_approver(db, current_user)
    request = _get_request_for_type(db, request_type, request_id)
    step = _check_supervisor_stage(request, instructor, role)
    if step == "hod":
        rejected_by_id = request.hod_id
        rejected_by_role = "HOD"
    elif step == "co_supervisor":
        rejected_by_id = request.co_supervisor_id
        rejected_by_role = "Co-supervisor"
    else:
        rejected_by_id = request.instructor_id
        rejected_by_role = "Supervisor"
    return _reject_supervisor_request(
        db,
        request,
        note,
        rejected_by_id=rejected_by_id,
        rejected_by_role=rejected_by_role,
    )


def resend_supervisor_request_email(
    db: Session, request_type: str, request_id: int, current_user: User
) -> ActionResponse:
    instructor, role = invoice_service.ensure_approver(db, current_user)
    request = _get_request_for_type(db, request_type, request_id)
    step = _check_supervisor_stage(request, instructor, role)
    student = db.get(User, request.student_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The student for this request was not found.",
        )
    try:
        # Old links stop working after a resend. Only the new link is valid.
        _invalidate_request_tokens(db, request.id, [step])
        token = _new_request_token(db, request.id, step)
        request.updated_at = utc_now()
        db.flush()
        _send_supervisor_email(
            db,
            request,
            instructor,
            student,
            token.token,
            step,
            approved_by_hod=(
                step == "teacher" and request.route == ROUTE_HOD_THEN_INSTRUCTOR
            ),
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("Could not resend the supervisor request email")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email. Check the SMTP settings and try again.",
        )
    return ActionResponse(
        message=f"Email resent to {instructor.email}.",
        status=request.status,
    )


# ---------------------------------------------------------------------------
# Unified approval panel
# ---------------------------------------------------------------------------

def _sort_key(value: datetime) -> float:
    return invoice_service.as_utc(value).timestamp()


def list_waiting_items(
    db: Session, current_user: User, urgent_only: bool = False
) -> List[ApprovalItemOut]:
    """List only items addressed to this approver and waiting for this approver.

    A HOD also sees Student Invoice applications that the HOD already approved
    and that wait for the instructor (awaiting_instructor=True). Those rows let
    the HOD send an urgent email to the instructor. Urgent items come first,
    then newest first. urgent_only=true keeps only urgent items.
    """
    instructor, role = invoice_service.ensure_approver(db, current_user)
    items: List[ApprovalItemOut] = []

    # a) Student Invoice applications
    invoice_query = db.query(Application).filter(
        or_(
            (Application.recipient_id == instructor.id)
            & (Application.status == STATUS_PENDING_HOD),
            (Application.teacher_id == instructor.id)
            & (Application.status == STATUS_PENDING_INSTRUCTOR),
        )
    )
    for application in invoice_query.all():
        item = invoice_service.serialize_application_item(db, application)
        item.waiting_for_me = True
        items.append(item)

    # HOD: applications already approved by this HOD and waiting for the instructor
    if role == "hod":
        awaiting_query = db.query(Application).filter(
            Application.recipient_id == instructor.id,
            Application.status == STATUS_PENDING_INSTRUCTOR,
            Application.route == ROUTE_HOD_THEN_INSTRUCTOR,
            Application.approved_by_hod == instructor.id,
        )
        for application in awaiting_query.all():
            item = invoice_service.serialize_application_item(db, application)
            item.waiting_for_me = False
            item.awaiting_instructor = True
            items.append(item)

    # b) FYP supervisor requests and c) Research supervisor requests
    request_query = db.query(SupervisorRequest).filter(
        or_(
            (SupervisorRequest.hod_id == instructor.id)
            & (SupervisorRequest.status == STATUS_PENDING_HOD),
            (SupervisorRequest.status == STATUS_PENDING_INSTRUCTOR)
            & (
                (SupervisorRequest.instructor_id == instructor.id)
                | (SupervisorRequest.co_supervisor_id == instructor.id)
            ),
        )
    )
    for request in request_query.all():
        item = serialize_supervisor_item(db, request)
        if request.status == STATUS_PENDING_HOD:
            item.waiting_for_me = True
            item.approver_role = "HOD"
            items.append(item)
            continue
        if request.instructor_id == instructor.id:
            # A dual request leaves this list once the supervisor approved.
            if (
                request.co_supervisor_id is not None
                and request.approved_by_instructor is not None
            ):
                continue
            item.waiting_for_me = True
            item.approver_role = "Supervisor"
            items.append(item)
        elif request.co_supervisor_id == instructor.id:
            if request.approved_by_co_supervisor is not None:
                continue
            item.waiting_for_me = True
            item.approver_role = "Co-supervisor"
            items.append(item)

    # Urgent first, then newest first.
    items.sort(
        key=lambda item: (1 if item.is_urgent else 0, _sort_key(item.created_at)),
        reverse=True,
    )
    if urgent_only:
        items = [item for item in items if item.is_urgent]
    return items


def get_approver_counts(db: Session, current_user: User) -> ApprovalCountsOut:
    instructor, _role = invoice_service.ensure_approver(db, current_user)
    waiting_items = [
        item for item in list_waiting_items(db, current_user) if item.waiting_for_me
    ]
    waiting = len(waiting_items)
    urgent_waiting = sum(1 for item in waiting_items if item.is_urgent)

    approved_invoices = (
        db.query(Application)
        .filter(
            or_(
                Application.approved_by_hod == instructor.id,
                Application.approved_by_instructor == instructor.id,
            )
        )
        .count()
    )
    approved_requests = (
        db.query(SupervisorRequest)
        .filter(
            or_(
                SupervisorRequest.approved_by_hod == instructor.id,
                SupervisorRequest.approved_by_instructor == instructor.id,
                SupervisorRequest.approved_by_co_supervisor == instructor.id,
            )
        )
        .count()
    )

    rejected_invoices = (
        db.query(Application)
        .filter(Application.rejected_by == instructor.id)
        .count()
    )
    rejected_requests = (
        db.query(SupervisorRequest)
        .filter(SupervisorRequest.rejected_by == instructor.id)
        .count()
    )
    return ApprovalCountsOut(
        waiting_for_me=waiting,
        approved_by_me=approved_invoices + approved_requests,
        rejected_by_me=rejected_invoices + rejected_requests,
        urgent_waiting=urgent_waiting,
    )


def approve_request(
    db: Session, request_type: str, request_id: int, current_user: User
) -> ActionResponse:
    if request_type == TYPE_INVOICE:
        return invoice_service.approve_application_as_user(db, request_id, current_user)
    return approve_supervisor_request_as_user(db, request_type, request_id, current_user)


def reject_request(
    db: Session,
    request_type: str,
    request_id: int,
    current_user: User,
    note: Optional[str],
) -> ActionResponse:
    if request_type == TYPE_INVOICE:
        return invoice_service.reject_application_as_user(
            db, request_id, current_user, note
        )
    return reject_supervisor_request_as_user(
        db, request_type, request_id, current_user, note
    )


def resend_request_email(
    db: Session, request_type: str, request_id: int, current_user: User
) -> ActionResponse:
    if request_type == TYPE_INVOICE:
        return invoice_service.resend_application_email(
            db, request_id, current_user
        )
    return resend_supervisor_request_email(db, request_type, request_id, current_user)


def mark_invoice_urgent(
    db: Session, application_id: int, current_user: User, reason: Optional[str]
) -> ActionResponse:
    return invoice_service.mark_urgent_as_hod(
        db, application_id, current_user, reason
    )


def send_invoice_urgent_to_instructor(
    db: Session, application_id: int, current_user: User, reason: Optional[str]
) -> ActionResponse:
    return invoice_service.send_urgent_to_instructor(
        db, application_id, current_user, reason
    )


# ---------------------------------------------------------------------------
# Public token operations for both request kinds
# ---------------------------------------------------------------------------

def get_action_info(db: Session, token_value: str) -> ActionInfoOut:
    application_token = (
        db.query(ApplicationToken)
        .filter(ApplicationToken.token == token_value)
        .first()
    )
    if application_token is not None:
        return invoice_service.get_action_info(db, token_value)

    record, request, message = _resolve_request_token(db, token_value)
    if record is None or request is None:
        return ActionInfoOut(
            valid=False, message=message, step=None, request_type=None,
            item=None, application=None,
        )
    return ActionInfoOut(
        valid=True,
        message="Use the buttons below to approve or reject this request.",
        step=record.step,
        request_type=request.request_type,
        item=serialize_supervisor_item(db, request),
        application=None,
    )


def approve_application_token(db: Session, token_value: str) -> ActionResponse:
    application_token = (
        db.query(ApplicationToken)
        .filter(ApplicationToken.token == token_value)
        .first()
    )
    if application_token is not None:
        return invoice_service.approve_application(db, token_value)

    record, request, message = _resolve_request_token(db, token_value)
    if record is None or request is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)

    record.used = True
    db.flush()
    if record.step == "hod":
        return _approve_request_at_hod(db, request)
    if record.step in ("supervisor", "co_supervisor"):
        return _approve_request_by_role(db, request, record.step)
    return _approve_request_at_instructor(db, request)


def reject_application_token(
    db: Session, token_value: str, note: Optional[str]
) -> ActionResponse:
    application_token = (
        db.query(ApplicationToken)
        .filter(ApplicationToken.token == token_value)
        .first()
    )
    if application_token is not None:
        return invoice_service.reject_application(db, token_value, note)

    record, request, message = _resolve_request_token(db, token_value)
    if record is None or request is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)

    record.used = True
    db.flush()
    if record.step == "hod":
        rejected_by_id = request.hod_id
        rejected_by_role = "HOD"
    elif record.step == "co_supervisor":
        rejected_by_id = request.co_supervisor_id
        rejected_by_role = "Co-supervisor"
    else:
        rejected_by_id = request.instructor_id
        rejected_by_role = "Supervisor"
    return _reject_supervisor_request(
        db,
        request,
        note,
        rejected_by_id=rejected_by_id,
        rejected_by_role=rejected_by_role,
    )


def resolve_request_download_token(
    db: Session, token_value: str
) -> Tuple[Optional[SupervisorRequest], Optional[Path], str]:
    """Resolve a single-use download link for an uploaded FYP request file."""
    record = (
        db.query(SupervisorRequestToken)
        .filter(
            SupervisorRequestToken.token == token_value,
            SupervisorRequestToken.step == "download",
        )
        .first()
    )
    if record is None:
        return None, None, "This download link is not valid."
    if record.used:
        return None, None, "This link has already been used."
    if invoice_service.as_utc(record.expires_at) < datetime.now(timezone.utc):
        record.used = True
        db.commit()
        return None, None, "This link has expired."
    request = db.get(SupervisorRequest, record.request_id)
    if request is None:
        return None, None, "This download link is not valid."
    path = _request_file_path(request)
    if path is None or not path.exists():
        return None, None, "The uploaded file was not found."
    record.used = True
    db.commit()
    return request, path, ""
