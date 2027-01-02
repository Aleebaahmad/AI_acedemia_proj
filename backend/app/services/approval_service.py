"""Business logic for supervisor requests and the unified approval panel.

Handles FYP and Research supervisor requests, plus one list of waiting items
for HOD and instructor accounts across all three request types:
- Student Invoice applications
- FYP supervisor requests
- Research supervisor requests
"""

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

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
    if record is None:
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
        hod_id=hod.id if hod else None,
        hod_name=hod.name if hod else None,
        hod_email=hod.email if hod else None,
        message=request.message,
        status=request.status,
        rejection_note=request.rejection_note,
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
        file_name=None,
        has_file=False,
        created_at=request.created_at,
        updated_at=request.updated_at,
    )


# ---------------------------------------------------------------------------
# Email for supervisor requests
# ---------------------------------------------------------------------------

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
    instructor = (
        db.get(Instructor, request.instructor_id) if request.instructor_id else None
    )
    co_supervisor = (
        db.get(Instructor, request.co_supervisor_id)
        if request.co_supervisor_id
        else None
    )
    hod = db.get(Instructor, request.hod_id) if request.hod_id else None
    message_text = request.message or "(No message)"

    info_rows: List[Tuple[str, str]] = [
        ("Student", student_line),
        ("Request type", type_label),
        ("Route", route_label),
    ]
    if hod is not None:
        info_rows.append(("HOD", hod.name))
    if instructor is not None:
        info_rows.append(
            (
                "Supervisor",
                f"{instructor.name} "
                f"({invoice_service.instructor_type_label(instructor.instructor_type) or 'Supervisor'})",
            )
        )
    if co_supervisor is not None:
        info_rows.append(
            (
                "Co-supervisor",
                f"{co_supervisor.name} "
                f"({invoice_service.instructor_type_label(co_supervisor.instructor_type) or 'Co-supervisor'})",
            )
        )
    info_rows.append(("Student message", message_text))

    if step == "hod":
        subject = f"{type_label} request: approval needed from {student.full_name}"
        intro = [
            f"{student_line} sent a {type_label} request.",
            "The HOD must approve it first. After approval, the supervisor gets a new email.",
        ]
        action_hint = "Approve to send the request to the supervisor. Reject needs a short note."
    elif approved_by_hod:
        subject = f"{type_label} request: HOD approved request from {student.full_name}"
        intro = [
            f"The HOD approved the {type_label} request from {student_line}.",
            "The request is addressed to you as the supervisor.",
        ]
        action_hint = "Approve to finish this request. Reject needs a short note."
    else:
        subject = f"{type_label} request: approval needed from {student.full_name}"
        intro = [
            f"{student_line} sent a {type_label} request.",
            "The request is addressed to you as the supervisor. It goes to you directly.",
        ]
        action_hint = "Approve to finish this request. Reject needs a short note."

    body_lines = [
        f"Dear {recipient.name},",
        "",
        *intro,
        "",
        f"Student: {student_line}",
        f"Request type: {type_label}",
        f"Route: {route_label}",
    ]
    if hod is not None:
        body_lines.append(f"HOD: {hod.name}")
    if instructor is not None:
        body_lines.append(
            f"Supervisor: {instructor.name} "
            f"({invoice_service.instructor_type_label(instructor.instructor_type) or 'Supervisor'})"
        )
    if co_supervisor is not None:
        body_lines.append(
            f"Co-supervisor: {co_supervisor.name} "
            f"({invoice_service.instructor_type_label(co_supervisor.instructor_type) or 'Co-supervisor'})"
        )
    body_lines.extend(
        [
            f"Student message: {message_text}",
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
        intro_lines=intro,
        info_rows=info_rows,
        message_text=message_text,
        approve_url=approve_url,
        reject_url=reject_url,
        footer_lines=[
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
        attachments=[],
    )


# ---------------------------------------------------------------------------
# Student operations for supervisor requests
# ---------------------------------------------------------------------------

def get_supervisor_options(db: Session) -> SupervisorOptionsOut:
    teachers = (
        db.query(Instructor)
        .filter(Instructor.instructor_type.in_(invoice_service.SUPERVISOR_TYPES))
        .order_by(Instructor.name.asc())
        .all()
    )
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
    if selected_route not in (ROUTE_INSTRUCTOR_ONLY, ROUTE_HOD_THEN_INSTRUCTOR):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a valid route: Instructor only or HOD then Instructor.",
        )
    clean_message = (message or "").strip()
    if not clean_message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please write a short message for the supervisor.",
        )
    if len(clean_message) > 2000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The message must be 2000 characters or less.",
        )

    supervisor = db.get(Instructor, instructor_id) if instructor_id else None
    if supervisor is None or supervisor.instructor_type not in invoice_service.SUPERVISOR_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a supervisor from the faculty list.",
        )
    if supervisor.instructor_type == "co_supervisor":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This faculty member can only be picked as a co-supervisor.",
        )

    co_supervisor: Optional[Instructor] = None
    if co_supervisor_id:
        co_supervisor = db.get(Instructor, co_supervisor_id)
        if (
            co_supervisor is None
            or co_supervisor.instructor_type not in invoice_service.SUPERVISOR_TYPES
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Choose a valid co-supervisor from the faculty list.",
            )
        if co_supervisor.id == supervisor.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The supervisor and co-supervisor must be different people.",
            )

    hod: Optional[Instructor] = None
    if selected_route == ROUTE_HOD_THEN_INSTRUCTOR:
        hod = db.get(Instructor, hod_id) if hod_id else None
        if hod is None or hod.role != "hod":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Choose a valid HOD for the HOD then Instructor route.",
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

    needs_email = not (supervisor.user_id is not None and (hod is None or hod.user_id is not None))
    if needs_email and (
        not invoice_service.has_email(supervisor)
        or (hod is not None and not invoice_service.has_email(hod))
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=invoice_service.FACULTY_NO_EMAIL_MESSAGE,
        )

    request = SupervisorRequest(
        student_id=current_user.id,
        project_id=linked_project.id if linked_project is not None else None,
        request_type=selected_type,
        route=selected_route,
        instructor_id=supervisor.id,
        co_supervisor_id=co_supervisor.id if co_supervisor is not None else None,
        hod_id=hod.id if hod is not None else None,
        message=clean_message,
        status=(
            STATUS_PENDING_HOD
            if selected_route == ROUTE_HOD_THEN_INSTRUCTOR
            else STATUS_PENDING_INSTRUCTOR
        ),
    )
    db.add(request)
    try:
        db.flush()
        target_recipient = hod if selected_route == ROUTE_HOD_THEN_INSTRUCTOR else supervisor
        step = "hod" if selected_route == ROUTE_HOD_THEN_INSTRUCTOR else "teacher"
        if invoice_service.has_email(target_recipient):
            token = _new_request_token(db, request.id, step)
            db.flush()
            _send_supervisor_email(
                db, request, target_recipient, current_user, token.token, step
            )
        if target_recipient and target_recipient.user_id:
            proj_suffix = f" for “{linked_project.title}”" if linked_project else ""
            db.add(
                Notification(
                    user_id=target_recipient.user_id,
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
        raise
    except Exception:
        db.rollback()
        target = "HOD" if selected_route == ROUTE_HOD_THEN_INSTRUCTOR else "supervisor"
        logger.exception("Could not send the supervisor request email to the %s", target)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not send the email to the {target}. Check the SMTP settings and try again.",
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
            link=f"/projects/{linked_project.id}" if linked_project else "/supervisor-requests",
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
    return ActionResponse(
        message="Request approved. The student is now assigned to you and notified.",
        status=STATUS_APPROVED,
    )


def _reject_supervisor_request(
    db: Session,
    request: SupervisorRequest,
    note: Optional[str],
    rejected_by_id: Optional[int] = None,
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
    _invalidate_request_tokens(db, request.id)
    rejector = db.get(Instructor, rejected_by_id) if rejected_by_id else None
    who = rejector.name if rejector else "Faculty"
    db.add(
        Notification(
            user_id=request.student_id,
            title="Supervision request declined",
            message=f"{who} declined your request: {clean_note[:180]}",
            category="supervision",
            link="/supervisor-requests",
        )
    )
    db.commit()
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
    """Verify the approver owns the current step. Return 'hod' or 'teacher'.

    The check uses the assignment, so a faculty member who is both HOD and
    supervisor can act in both roles.
    """
    if request.status == STATUS_PENDING_HOD:
        if request.hod_id != instructor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This request is not addressed to you.",
            )
        return "hod"
    if request.status == STATUS_PENDING_INSTRUCTOR:
        if request.instructor_id != instructor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This request is not assigned to you.",
            )
        return "teacher"
    if request.hod_id == instructor.id or request.instructor_id == instructor.id:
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
    rejected_by_id = request.hod_id if step == "hod" else request.instructor_id
    return _reject_supervisor_request(
        db, request, note, rejected_by_id=rejected_by_id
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


def list_waiting_items(db: Session, current_user: User) -> List[ApprovalItemOut]:
    """List only items addressed to this approver and waiting for this approver."""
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

    # b) FYP supervisor requests and c) Research supervisor requests
    request_query = db.query(SupervisorRequest).filter(
        or_(
            (SupervisorRequest.hod_id == instructor.id)
            & (SupervisorRequest.status == STATUS_PENDING_HOD),
            (SupervisorRequest.instructor_id == instructor.id)
            & (SupervisorRequest.status == STATUS_PENDING_INSTRUCTOR),
        )
    )
    for request in request_query.all():
        item = serialize_supervisor_item(db, request)
        item.waiting_for_me = True
        items.append(item)

    items.sort(key=lambda item: _sort_key(item.created_at), reverse=True)
    return items


def get_approver_counts(db: Session, current_user: User) -> ApprovalCountsOut:
    instructor, _role = invoice_service.ensure_approver(db, current_user)
    waiting = len(list_waiting_items(db, current_user))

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
    rejected_by_id = (
        request.hod_id if record.step == "hod" else request.instructor_id
    )
    return _reject_supervisor_request(db, request, note, rejected_by_id=rejected_by_id)
