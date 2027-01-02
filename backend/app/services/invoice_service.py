"""Business logic for the Student Invoice module.

Handles file validation, text extraction, instructor matching, token handling,
email sending (SMTP or DEV MODE console output), and approval routing.

Routes:
- hod_then_instructor: student upload -> HOD email -> HOD approve -> instructor email
  -> instructor approve or reject.
- hod_only: student upload -> HOD email -> HOD approve or reject.
- instructor_only: student upload -> instructor email -> instructor approve or reject.

Approvers can also act from their login pages.
"""

import html as html_lib
import logging
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path
from typing import List, Optional, Tuple
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR, settings
from app.models.invoices import Application, ApplicationToken, Instructor, utc_now
from app.models.research import User
from app.schemas.approvals import ApprovalItemOut
from app.schemas.invoices import ActionInfoOut, ActionResponse, ApplicationOut


logger = logging.getLogger("academia_iq")

UPLOAD_DIR = BASE_DIR / "uploads"
MAX_ATTACH_BYTES = 10 * 1024 * 1024
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_UPLOAD_BYTES = MAX_FILE_BYTES
ALLOWED_EXTENSIONS = (".pdf", ".docx")

STATUS_PENDING_HOD = "Pending at HOD"
STATUS_PENDING_INSTRUCTOR = "Pending at Instructor"
STATUS_PENDING_TEACHER = STATUS_PENDING_INSTRUCTOR  # backward-compatible alias
STATUS_APPROVED = "Approved"
STATUS_REJECTED = "Rejected"

ROUTE_HOD_THEN_INSTRUCTOR = "hod_then_instructor"
ROUTE_HOD_ONLY = "hod_only"
ROUTE_INSTRUCTOR_ONLY = "instructor_only"
ROUTE_LABELS = {
    ROUTE_HOD_THEN_INSTRUCTOR: "HOD then Instructor",
    ROUTE_HOD_ONLY: "HOD only",
    ROUTE_INSTRUCTOR_ONLY: "Instructor only",
}
ROUTES = tuple(ROUTE_LABELS.keys())

ROLE_ALIASES = {
    "researcher": "student",
    "admin": "administrator",
    "fyp_coordinator": "coordinator",
    "teacher": "instructor",
}

HOD_NOT_FOUND_MESSAGE = (
    "Your application must include the full name of the HOD it is addressed to."
)
INSTRUCTOR_NOT_FOUND_MESSAGE = (
    "Your application must include the full name of the instructor it is addressed to."
)
FACULTY_NO_EMAIL_MESSAGE = (
    "This faculty member has no email address yet. Ask the administrator to add it."
)
MAX_URGENCY_REASON = 200
URGENCY_REQUIRED_MESSAGE = "Please give a reason for the urgent request."
URGENCY_TOO_LONG_MESSAGE = "The urgency reason must be 200 characters or less."
URGENT_SUBJECT_PREFIX = "[URGENT] "

INSTRUCTOR_TYPE_LABELS = {
    "supervisor": "Supervisor / Co-supervisor",
    "co_supervisor": "Co-supervisor",
}
SUPERVISOR_TYPES = ("supervisor", "co_supervisor")


def instructor_type_label(value: Optional[str]) -> str:
    """Return the display label for an instructor type."""
    return INSTRUCTOR_TYPE_LABELS.get(value or "", value or "")


def has_email(instructor: Optional[Instructor]) -> bool:
    return bool(instructor is not None and (instructor.email or "").strip())


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_space(text: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def _as_utc(value: datetime) -> datetime:
    """SQLite returns naive datetimes. Treat them as UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


# Public alias used by other services.
as_utc = _as_utc


def _norm_role(user: User) -> str:
    role = (user.role or "student").strip().lower()
    return ROLE_ALIASES.get(role, role)


def ensure_student(user: User) -> None:
    if _norm_role(user) != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The Student Invoice page is for student accounts only.",
        )


def ensure_approver(db: Session, user: User) -> Tuple[Instructor, str]:
    """Return the linked instructor row and normalized role for an approver."""
    role = _norm_role(user)
    if role not in ("hod", "instructor", "supervisor", "co_supervisor", "coordinator", "administrator"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is for authorized faculty accounts only.",
        )
    instructor = db.query(Instructor).filter(Instructor.user_id == user.id).first()
    if instructor is None:
        # Auto-create a linked directory profile for active faculty accounts missing one.
        instructor = Instructor(
            name=user.full_name,
            email=user.email,
            role="hod" if role == "hod" else "teacher",
            department=user.department,
            user_id=user.id,
            instructor_type="co_supervisor" if role == "co_supervisor" else "supervisor",
            designation="HOD" if role == "hod" else "Faculty Member",
        )
        db.add(instructor)
        db.commit()
        db.refresh(instructor)
    return instructor, role


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def extract_text(filename: str, content: bytes) -> str:
    """Extract plain text from a .pdf or .docx file."""
    lower_name = filename.lower()
    if lower_name.endswith(".pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(content))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages).strip()
        except Exception:
            logger.exception("PDF text extraction failed for %s", filename)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not read the PDF file. Upload a valid .pdf document.",
            )

    if lower_name.endswith(".docx"):
        try:
            from docx import Document

            document = Document(BytesIO(content))
            parts = [paragraph.text for paragraph in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    parts.extend(cell.text for cell in row.cells)
            return "\n".join(parts).strip()
        except Exception:
            logger.exception("DOCX text extraction failed for %s", filename)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not read the DOCX file. Upload a valid .docx document.",
            )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Only .docx and .pdf files are accepted.",
    )


# ---------------------------------------------------------------------------
# Instructor directory matching
# ---------------------------------------------------------------------------

INSTRUCTOR_CONTEXT_RE = re.compile(
    r"\b(?:forwarded\s+to|addressed\s+to|course\s+instructor|instructor|"
    r"teacher|supervisor|co[-\s]?supervisor|supervised\s+by|"
    r"under\s+(?:the\s+)?supervision\s+of)\b",
    re.IGNORECASE,
)
HOD_CONTEXT_RE = re.compile(
    r"\b(?:hod|head\s+of\s+(?:the\s+)?department|chairman|chairperson)\b",
    re.IGNORECASE,
)


def _segments(text: str) -> List[str]:
    return [
        _normalize_space(line)
        for line in (text or "").splitlines()
        if line.strip()
    ]


def _context_level(segments: List[str], index: int, pattern: re.Pattern) -> int:
    """Return 2 for a label on the same line, 1 on a neighbour line, else 0."""
    if pattern.search(segments[index]):
        return 2
    for pos in (index - 1, index + 1):
        if 0 <= pos < len(segments) and pattern.search(segments[pos]):
            return 1
    return 0


def _match_full_name(
    instructors: List[Instructor],
    text: str,
    context_re: Optional[re.Pattern] = None,
) -> Optional[Instructor]:
    """Find the faculty member whose full name is named in the text.

    Whole names only, with word boundaries. A shorter name that sits inside a
    longer matched name is ignored. When several names appear, a name in an
    addressee/label context wins, then the longest name, then the earliest one.
    """
    segments = _segments(text)
    if not segments:
        return None
    candidates = []
    for instructor in instructors:
        name = _normalize_space(instructor.name)
        if not name:
            continue
        pattern = re.compile(
            r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])"
        )
        for index, segment in enumerate(segments):
            for found in pattern.finditer(segment):
                candidates.append(
                    (
                        instructor,
                        index,
                        found.start(),
                        found.end(),
                        _context_level(segments, index, context_re)
                        if context_re
                        else 0,
                    )
                )
    if not candidates:
        return None
    # Drop a match that overlaps a longer matched name (a short name that is
    # part of another faculty member's full name).
    candidates.sort(key=lambda item: (-(item[3] - item[2]), item[1], item[2]))
    kept = []
    occupied = {}
    for item in candidates:
        spans = occupied.setdefault(item[1], [])
        if any(item[2] < end and start < item[3] for start, end in spans):
            continue
        spans.append((item[2], item[3]))
        kept.append(item)
    preferred = [item for item in kept if item[4]] or kept
    preferred.sort(
        key=lambda item: (
            -item[4],
            -len(_normalize_space(item[0].name)),
            item[1],
            item[2],
        )
    )
    return preferred[0][0]


def match_hod(db: Session, text: str) -> Optional[Instructor]:
    """Find the HOD whose full name appears in the document text."""
    hods = db.query(Instructor).filter(Instructor.role == "hod").all()
    return _match_full_name(hods, text, HOD_CONTEXT_RE)


def match_teacher(
    db: Session, text: str, exclude_id: Optional[int] = None
) -> Optional[Instructor]:
    """Find the supervisor or co-supervisor named in the document text.

    When exclude_id is given (the matched HOD), other faculty are preferred.
    This keeps a person who is both HOD and supervisor from taking the
    instructor step when another instructor is named in the document.
    """
    teachers = (
        db.query(Instructor)
        .filter(Instructor.instructor_type.in_(SUPERVISOR_TYPES))
        .all()
    )
    if exclude_id is not None:
        others = [item for item in teachers if item.id != exclude_id]
        match = _match_full_name(others, text, INSTRUCTOR_CONTEXT_RE)
        if match is not None:
            return match
    return _match_full_name(teachers, text, INSTRUCTOR_CONTEXT_RE)


def match_teacher_name(db: Session, teacher_name: Optional[str]) -> Optional[Instructor]:
    """Match an optional typed teacher name against the instructor directory."""
    query = _normalize_space(teacher_name)
    if not query:
        return None
    best: Optional[Instructor] = None
    teachers = (
        db.query(Instructor)
        .filter(Instructor.instructor_type.in_(SUPERVISOR_TYPES))
        .all()
    )
    for instructor in teachers:
        name = _normalize_space(instructor.name)
        if not name:
            continue
        pattern = re.compile(
            r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])"
        )
        if pattern.search(query):
            if best is None or len(name) > len(_normalize_space(best.name)):
                best = instructor
    return best


# ---------------------------------------------------------------------------
# Email sending
# ---------------------------------------------------------------------------

def build_action_url(token: str, action: str) -> str:
    base = settings.FRONTEND_URL.strip().rstrip("/") or "http://localhost:5173"
    return f"{base}/approval-action/{token}?action={action}"


def build_download_url(token: str) -> str:
    """Build a single-use file download link through the frontend proxy."""
    base = settings.FRONTEND_URL.strip().rstrip("/") or "http://localhost:5173"
    return f"{base}/api/v1/invoices/download/{token}"


def resolve_file_path(application: Application) -> Path:
    """Return the path of the stored upload for an application."""
    return UPLOAD_DIR / Path(application.file_path).name


def _attachment_for(application: Application) -> Optional[dict]:
    """Read the uploaded application file as an email attachment."""
    path = resolve_file_path(application)
    if not path.exists():
        return None
    content = path.read_bytes()
    lower = application.file_name.lower()
    if lower.endswith(".pdf"):
        return {
            "filename": application.file_name,
            "content": content,
            "maintype": "application",
            "subtype": "pdf",
        }
    return {
        "filename": application.file_name,
        "content": content,
        "maintype": "application",
        "subtype": "vnd.openxmlformats-officedocument.wordprocessingml.document",
    }


def _file_size(application: Application) -> int:
    if application.file_size:
        return application.file_size
    path = resolve_file_path(application)
    try:
        return path.stat().st_size
    except OSError:
        return 0


def send_email(
    to_email: str,
    subject: str,
    body: str,
    approve_url: str = "",
    reject_url: str = "",
    html_body: Optional[str] = None,
    attachments: Optional[List[dict]] = None,
    urgent: bool = False,
) -> None:
    """Send an email over SMTP, or print it to the backend console in DEV MODE.

    Urgent emails get the subject prefix "[URGENT] " and high-priority headers.
    """
    attachments = attachments or []
    if urgent and not subject.startswith(URGENT_SUBJECT_PREFIX):
        subject = f"{URGENT_SUBJECT_PREFIX}{subject}"
    if not settings.smtp_configured:
        lines = [
            "",
            "=" * 72,
            "[DEV MODE] SMTP is not configured. The email was not sent.",
            f"To: {to_email}",
            f"Subject: {subject}",
        ]
        if urgent:
            lines.append("Priority: urgent (X-Priority: 1)")
        if approve_url:
            lines.append(f"Approve link: {approve_url}")
        if reject_url:
            lines.append(f"Reject link:  {reject_url}")
        for att in attachments:
            lines.append(f"Attachment: {att['filename']} ({len(att['content'])} bytes)")
        lines.extend(["-" * 72, body, "=" * 72, ""])
        print("\n".join(lines), flush=True)
        logger.info(
            "DEV MODE: SMTP is not configured. Email not sent to %s (subject: %s).",
            to_email, subject,
        )
        return

    message = EmailMessage()
    message["From"] = settings.smtp_from_address
    message["To"] = to_email
    message["Subject"] = subject
    if urgent:
        message["Priority"] = "urgent"
        message["X-Priority"] = "1"
    message.set_content(body)
    if html_body:
        message.add_alternative(html_body, subtype="html")
    for att in attachments:
        message.add_attachment(
            att["content"],
            maintype=att["maintype"],
            subtype=att["subtype"],
            filename=att["filename"],
        )

    host = settings.SMTP_HOST.strip()
    port = int(settings.SMTP_PORT or 587)
    user = settings.SMTP_USER.strip()
    password = settings.SMTP_PASSWORD

    server = None
    try:
        if port == 465:
            # Port 465 uses SSL from the start.
            server = smtplib.SMTP_SSL(
                host, port, timeout=20, context=ssl.create_default_context()
            )
        else:
            server = smtplib.SMTP(host, port, timeout=20)
            server.ehlo()
            # Port 587 must use STARTTLS. Other ports use it when offered.
            if port == 587 or server.has_extn("starttls"):
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
        if user:
            server.login(user, password)
        server.sendmail(settings.smtp_from_address, [to_email], message.as_string())
        names = ", ".join(att["filename"] for att in attachments)
        logger.info(
            "SMTP email sent to %s from %s via %s:%s (subject: %s%s).",
            to_email, settings.smtp_from_address, host, port, subject,
            f", attachments: {names}" if names else "",
        )
    except smtplib.SMTPAuthenticationError as exc:
        # The error text does not contain the password. Never log it.
        logger.error(
            "SMTP login failed for %s on %s:%s: %s. Check SMTP_USER and SMTP_PASSWORD.",
            user or "(no user)", host, port, exc,
        )
        raise
    except (smtplib.SMTPException, OSError) as exc:
        logger.error(
            "SMTP error on %s:%s: %s: %s", host, port, type(exc).__name__, exc
        )
        raise
    finally:
        if server is not None:
            try:
                server.quit()
            except (smtplib.SMTPException, OSError):
                pass


def build_email_html(
    intro_lines: List[str],
    info_rows: List[Tuple[str, str]],
    approve_url: str,
    reject_url: str,
    footer_lines: List[str],
    urgent_reason: Optional[str] = None,
) -> str:
    """Build an HTML email body with info rows and Approve / Reject buttons.

    When urgent_reason is given, a red URGENT APPLICATION banner is added at
    the top of the body.
    """
    def esc(value: str) -> str:
        return html_lib.escape(str(value or ""))

    urgent_html = ""
    if urgent_reason:
        urgent_html = (
            "<div style='margin:0 0 16px 0;padding:12px 14px;background:#FEF2F2;"
            "border:1px solid #FECACA;border-radius:8px;'>"
            "<div style='font-size:14px;font-weight:700;color:#B91C1C;"
            "letter-spacing:0.04em;'>URGENT APPLICATION</div>"
            f"<div style='margin-top:4px;color:#991B1B;'>Reason: {esc(urgent_reason)}</div>"
            "</div>"
        )

    intro_html = "".join(
        f"<p style='margin:0 0 12px 0;'>{esc(line)}</p>" for line in intro_lines
    )
    rows_html = "".join(
        "<tr>"
        f"<td style='padding:6px 12px 6px 0;color:#64748b;vertical-align:top;'>{esc(label)}</td>"
        f"<td style='padding:6px 0;color:#0f172a;vertical-align:top;'>{esc(value)}</td>"
        "</tr>"
        for label, value in info_rows
    )
    buttons_html = ""
    if approve_url or reject_url:
        parts = []
        if approve_url:
            parts.append(
                f"<a href='{esc(approve_url)}' style='display:inline-block;"
                "padding:10px 18px;margin-right:10px;border-radius:8px;"
                "background:#059669;color:#ffffff;text-decoration:none;"
                "font-weight:600;'>Approve</a>"
            )
        if reject_url:
            parts.append(
                f"<a href='{esc(reject_url)}' style='display:inline-block;"
                "padding:10px 18px;border-radius:8px;border:1px solid #e11d48;"
                "color:#e11d48;text-decoration:none;font-weight:600;'>Reject</a>"
            )
        buttons_html = (
            "<div style='margin:20px 0 8px 0;'>" + "".join(parts) + "</div>"
        )
    footer_html = "".join(
        f"<p style='margin:8px 0 0 0;font-size:12px;color:#64748b;'>{esc(line)}</p>"
        for line in footer_lines
    )
    return (
        "<div style='font-family:Arial,Helvetica,sans-serif;font-size:14px;"
        "line-height:1.5;color:#0f172a;max-width:600px;'>"
        f"{urgent_html}"
        f"{intro_html}"
        f"<table style='border-collapse:collapse;margin:12px 0;'>{rows_html}</table>"
        f"{buttons_html}"
        f"{footer_html}"
        "</div>"
    )


# ---------------------------------------------------------------------------
# Tokens
# ---------------------------------------------------------------------------

def _new_token(db: Session, application_id: int, step: str) -> ApplicationToken:
    token = ApplicationToken(
        application_id=application_id,
        step=step,
        token=secrets.token_urlsafe(32),
        used=False,
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=settings.INVOICE_TOKEN_EXPIRE_HOURS),
    )
    db.add(token)
    return token


def _invalidate_tokens(
    db: Session, application_id: int, steps: Optional[List[str]] = None
) -> None:
    """Mark unused tokens as used. Limit to given steps when provided."""
    query = db.query(ApplicationToken).filter(
        ApplicationToken.application_id == application_id,
        ApplicationToken.used == False,  # noqa: E712
    )
    if steps:
        query = query.filter(ApplicationToken.step.in_(steps))
    query.update({"used": True})


def _send_approval_request(
    db: Session,
    application: Application,
    recipient: Instructor,
    student: User,
    token: str,
    step: str,
    approved_by_hod: bool = False,
) -> None:
    """Send one Student Invoice approval email to the HOD or the instructor."""
    if not has_email(recipient):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=FACULTY_NO_EMAIL_MESSAGE
        )
    approve_url = build_action_url(token, "approve")
    reject_url = build_action_url(token, "reject")
    hours = settings.INVOICE_TOKEN_EXPIRE_HOURS
    route = application.route or ROUTE_HOD_THEN_INSTRUCTOR
    route_label = ROUTE_LABELS.get(route, route)
    student_line = f"{student.full_name} ({student.email})"
    is_urgent = bool(application.is_urgent)
    urgency_reason = (application.urgency_reason or "").strip()

    # Attach the file when it is 10 MB or smaller. Larger files get a single-use link.
    attachments: List[dict] = []
    attachment_lines: List[str] = []
    if _file_size(application) > MAX_ATTACH_BYTES:
        download_token = _new_token(db, application.id, "download")
        download_url = build_download_url(download_token.token)
        size_mb = round(_file_size(application) / (1024 * 1024), 1)
        attachment_lines.append(
            f"The uploaded file is larger than 10 MB ({size_mb} MB). "
            "It is not attached to this email. Download it with this secure "
            f"single-use link (valid for {hours} hours): {download_url}"
        )
        attachment_status = f"Download link: {download_url}"
    else:
        attachment = _attachment_for(application)
        if attachment is not None:
            attachments.append(attachment)
            attachment_lines.append(
                f"The uploaded file is attached: {application.file_name}"
            )
            attachment_status = f"Attached: {application.file_name}"
        else:
            attachment_status = "File not found on the server."

    info_rows: List[Tuple[str, str]] = [
        ("Student", student_line),
        ("Request type", "Student Invoice"),
        ("Route", route_label),
        ("Attachment", attachment_status),
    ]

    if step == "hod":
        subject = f"Student Invoice: approval needed for {application.file_name}"
        header = (
            f"{student_line} submitted a Student Invoice application "
            "that needs HOD approval."
        )
        if route == ROUTE_HOD_ONLY:
            action_hint = (
                "Approve to finish this request. This route needs only HOD approval. "
                "Reject needs a short note."
            )
        else:
            action_hint = (
                "Approve to send the request to the instructor. Reject needs a short note."
            )
    elif step == "teacher" and approved_by_hod:
        subject = f"Student Invoice: HOD approved {application.file_name}"
        header = f"The HOD approved the Student Invoice application from {student_line}."
        action_hint = "Approve to finish this request. Reject needs a short note."
    else:
        subject = f"Student Invoice: approval needed for {application.file_name}"
        header = (
            f"{student_line} submitted a Student Invoice application "
            "that needs instructor approval."
        )
        action_hint = "Approve to finish this request. Reject needs a short note."

    body_lines = [f"Dear {recipient.name},", ""]
    if is_urgent:
        body_lines.extend(
            [
                "URGENT APPLICATION",
                f"Reason: {urgency_reason}",
                "",
            ]
        )
    body_lines.extend(
        [
            header,
            "",
            f"Student\t{student_line}",
            "Request type\tStudent Invoice",
            f"Route\t{route_label}",
            f"Attachment\t{attachment_status}",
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
    html_body = build_email_html(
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
        urgent_reason=urgency_reason if is_urgent else None,
    )
    send_email(
        recipient.email,
        subject,
        "\n".join(body_lines),
        approve_url=approve_url,
        reject_url=reject_url,
        html_body=html_body,
        attachments=attachments,
        urgent=is_urgent,
    )


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

def serialize_application(db: Session, application: Application) -> ApplicationOut:
    recipient = (
        db.get(Instructor, application.recipient_id) if application.recipient_id else None
    )
    teacher = db.get(Instructor, application.teacher_id) if application.teacher_id else None
    student = db.get(User, application.student_id) if application.student_id else None
    route = application.route or ROUTE_HOD_THEN_INSTRUCTOR
    hod = recipient if (recipient is not None and recipient.role == "hod") else None
    return ApplicationOut(
        id=application.id,
        file_name=application.file_name,
        route=route,
        route_label=ROUTE_LABELS.get(route, route),
        recipient_name=application.recipient_name,
        recipient_role=(recipient.role if recipient else "teacher"),
        hod_name=hod.name if hod else None,
        hod_email=hod.email if hod else None,
        teacher_name=teacher.name if teacher else None,
        teacher_type=teacher.instructor_type if teacher else None,
        student_name=student.full_name if student else None,
        student_email=student.email if student else None,
        note=application.note,
        is_urgent=bool(application.is_urgent),
        urgency_reason=application.urgency_reason,
        status=application.status,
        rejection_note=application.rejection_note,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


def serialize_application_item(db: Session, application: Application) -> ApprovalItemOut:
    """Turn a Student Invoice application into a unified panel item."""
    app = serialize_application(db, application)
    teacher = db.get(Instructor, application.teacher_id) if application.teacher_id else None
    return ApprovalItemOut(
        request_type="invoice",
        type_label="Student Invoice",
        id=application.id,
        route=app.route,
        route_label=app.route_label,
        student_name=app.student_name,
        student_email=app.student_email,
        hod_name=app.hod_name,
        hod_email=app.hod_email,
        instructor_name=app.teacher_name,
        instructor_email=teacher.email if teacher else None,
        instructor_type=app.teacher_type,
        message=application.note,
        is_urgent=bool(application.is_urgent),
        urgency_reason=application.urgency_reason,
        status=application.status,
        rejection_note=application.rejection_note,
        file_name=application.file_name,
        has_file=bool(application.file_path),
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


# ---------------------------------------------------------------------------
# Student operations
# ---------------------------------------------------------------------------

def list_applications(db: Session, current_user: User) -> List[ApplicationOut]:
    ensure_student(current_user)
    rows = (
        db.query(Application)
        .filter(Application.student_id == current_user.id)
        .order_by(Application.created_at.desc())
        .all()
    )
    return [serialize_application(db, row) for row in rows]


def submit_application(
    db: Session,
    current_user: User,
    filename: Optional[str],
    content: bytes,
    teacher_name: Optional[str],
    route: Optional[str] = None,
    is_urgent: bool = False,
    urgency_reason: Optional[str] = None,
) -> ApplicationOut:
    ensure_student(current_user)

    selected_route = (route or ROUTE_HOD_THEN_INSTRUCTOR).strip().lower()
    if selected_route not in ROUTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Choose a valid approval route: HOD then Instructor, HOD only, "
                "or Instructor only."
            ),
        )
    needs_hod = selected_route in (ROUTE_HOD_THEN_INSTRUCTOR, ROUTE_HOD_ONLY)
    needs_instructor = selected_route in (
        ROUTE_HOD_THEN_INSTRUCTOR,
        ROUTE_INSTRUCTOR_ONLY,
    )

    safe_name = (filename or "").split("/")[-1].split("\\")[-1].strip()
    if not safe_name or not safe_name.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .docx and .pdf files are accepted. Upload a Word or PDF file.",
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds the maximum allowed size of 25 MB.",
        )

    extracted = extract_text(safe_name, content)
    if not extracted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No text could be extracted from the file. Upload a document with readable text.",
        )

    hod: Optional[Instructor] = None
    teacher: Optional[Instructor] = None

    if needs_hod:
        hod = match_hod(db, extracted)
        if hod is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=HOD_NOT_FOUND_MESSAGE,
            )

    if needs_instructor:
        teacher = match_teacher(db, extracted, exclude_id=hod.id if hod else None)
        if teacher is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=INSTRUCTOR_NOT_FOUND_MESSAGE,
            )

    if hod is not None and not has_email(hod):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=FACULTY_NO_EMAIL_MESSAGE
        )
    if teacher is not None and not has_email(teacher):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=FACULTY_NO_EMAIL_MESSAGE
        )

    if teacher is not None and teacher_name and teacher_name.strip():
        entered = match_teacher_name(db, teacher_name)
        if entered is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "The teacher name you entered does not match an instructor in the "
                    "instructor directory."
                ),
            )
        if entered.id != teacher.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The teacher name you entered does not match the teacher named in the document.",
            )

    clean_urgency: Optional[str] = None
    if is_urgent:
        clean_urgency = (urgency_reason or "").strip()
        if not clean_urgency:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=URGENCY_REQUIRED_MESSAGE,
            )
        if len(clean_urgency) > MAX_URGENCY_REASON:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=URGENCY_TOO_LONG_MESSAGE,
            )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    extension = ".pdf" if safe_name.lower().endswith(".pdf") else ".docx"
    stored_name = f"{uuid4().hex}{extension}"
    stored_path = UPLOAD_DIR / stored_name
    stored_path.write_bytes(content)

    try:
        if selected_route == ROUTE_INSTRUCTOR_ONLY:
            recipient_name = teacher.name
            recipient_id = None
            initial_status = STATUS_PENDING_INSTRUCTOR
            step = "teacher"
            recipient = teacher
        else:
            recipient_name = hod.name
            recipient_id = hod.id
            initial_status = STATUS_PENDING_HOD
            step = "hod"
            recipient = hod

        application = Application(
            student_id=current_user.id,
            file_name=safe_name,
            file_path=f"uploads/{stored_name}",
            file_size=len(content),
            extracted_text=extracted,
            route=selected_route,
            recipient_name=recipient_name,
            recipient_id=recipient_id,
            teacher_id=teacher.id if needs_instructor else None,
            is_urgent=bool(is_urgent),
            urgency_reason=clean_urgency,
            status=initial_status,
        )
        db.add(application)
        db.flush()
        token = _new_token(db, application.id, step)
        db.flush()
        _send_approval_request(
            db,
            application,
            recipient,
            current_user,
            token.token,
            step,
            approved_by_hod=False,
        )
        db.commit()
        db.refresh(application)
        return serialize_application(db, application)
    except HTTPException:
        db.rollback()
        stored_path.unlink(missing_ok=True)
        raise
    except Exception:
        db.rollback()
        stored_path.unlink(missing_ok=True)
        target = "instructor" if selected_route == ROUTE_INSTRUCTOR_ONLY else "HOD"
        logger.exception("Could not send the Student Invoice email to the %s", target)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not send the email to the {target}. Check the SMTP settings and try again.",
        )


# ---------------------------------------------------------------------------
# Approval state transitions
# ---------------------------------------------------------------------------

def _send_student_status_email(
    db: Session,
    application: Application,
    kind: str,
    rejection_note: Optional[str] = None,
    rejected_by_id: Optional[int] = None,
    rejected_by_role: Optional[str] = None,
) -> None:
    """Email the student about HOD approval, final approval, or rejection.

    This is best-effort. A failure is logged and never rolls back the decision.
    kind is 'hod_approved', 'approved', or 'rejected'.
    """
    try:
        student = (
            db.get(User, application.student_id) if application.student_id else None
        )
        student_email = (student.email or "").strip() if student is not None else ""
        if not student_email:
            logger.warning(
                "Student status email (%s) skipped for application %s: no student email.",
                kind, application.id,
            )
            return
        route = application.route or ROUTE_HOD_THEN_INSTRUCTOR
        route_label = ROUTE_LABELS.get(route, route)
        student_name = (student.full_name or "Student").strip()
        student_line = f"{student_name} ({student_email})"
        file_name = application.file_name

        if kind == "hod_approved":
            subject = "AcademiaIQ: HOD approved - sent to instructor"
            role_label = "HOD"
            verb = "approved"
        elif kind == "approved":
            subject = "AcademiaIQ: Your invoice application was approved"
            role_label = "HOD" if route == ROUTE_HOD_ONLY else "Instructor"
            verb = "approved"
        else:
            subject = "AcademiaIQ: Your invoice application was rejected"
            verb = "rejected"
            role_label = (rejected_by_role or "").strip()
            if not role_label:
                actor = (
                    db.get(Instructor, rejected_by_id)
                    if rejected_by_id
                    else None
                )
                if (
                    actor is not None
                    and actor.role == "hod"
                    and actor.id == application.recipient_id
                ):
                    role_label = "HOD"
                elif route == ROUTE_HOD_ONLY:
                    role_label = "HOD"
                else:
                    role_label = "Instructor"

        header = (
            f"The {role_label} {verb} the Student Invoice application "
            f"from {student_line}."
        )

        # Attachment row: attached when 10 MB or smaller, else a single-use link.
        if _file_size(application) > MAX_ATTACH_BYTES:
            download_token = _new_token(db, application.id, "download")
            db.commit()
            attachment_status = (
                f"Download link: {build_download_url(download_token.token)}"
            )
        else:
            attachment_status = f"Attached: {file_name}"

        info_rows: List[Tuple[str, str]] = [
            ("Student", student_line),
            ("Request type", "Student Invoice"),
            ("Route", route_label),
            ("Attachment", attachment_status),
        ]
        body_lines = [
            f"Dear {student_name},",
            "",
            header,
            "",
            f"Student\t{student_line}",
            "Request type\tStudent Invoice",
            f"Route\t{route_label}",
            f"Attachment\t{attachment_status}",
        ]
        if kind == "rejected":
            note_text = (
                rejection_note or application.rejection_note or ""
            ).strip() or "No reason was given."
            info_rows.append(("Rejection note", note_text))
            body_lines.append(f"Rejection note\t{note_text}")
        base = settings.FRONTEND_URL.strip().rstrip("/") or "http://localhost:5173"
        dashboard_url = f"{base}/invoices"
        footer_line = "Open the Student Invoice page in AcademiaIQ to see the full details."
        body_lines.extend(["", footer_line, dashboard_url])
        html_body = build_email_html(
            intro_lines=[header],
            info_rows=info_rows,
            approve_url="",
            reject_url="",
            footer_lines=[footer_line, dashboard_url],
        )
        send_email(
            student_email,
            subject,
            "\n".join(body_lines),
            html_body=html_body,
        )
    except Exception:
        logger.exception(
            "Could not send the student status email (%s) for application %s",
            kind, application.id,
        )


def _approve_at_hod(db: Session, application: Application) -> ActionResponse:
    """Approve at HOD stage. Finish for HOD-only, or send to the instructor."""
    if (application.route or ROUTE_HOD_THEN_INSTRUCTOR) == ROUTE_HOD_ONLY:
        _invalidate_tokens(db, application.id, ["hod"])
        application.status = STATUS_APPROVED
        application.approved_by_hod = application.recipient_id
        application.updated_at = utc_now()
        db.commit()
        _send_student_status_email(db, application, "approved")
        return ActionResponse(
            message="Application approved. The student can now see the Approved status.",
            status=STATUS_APPROVED,
        )

    teacher = (
        db.get(Instructor, application.teacher_id) if application.teacher_id else None
    )
    student = db.get(User, application.student_id)
    if teacher is None or student is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The instructor or student for this application was not found.",
        )
    if not has_email(teacher):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=FACULTY_NO_EMAIL_MESSAGE
        )
    _invalidate_tokens(db, application.id, ["hod"])
    next_token = _new_token(db, application.id, "teacher")
    application.status = STATUS_PENDING_INSTRUCTOR
    application.approved_by_hod = application.recipient_id
    application.updated_at = utc_now()
    try:
        db.flush()
        _send_approval_request(
            db,
            application,
            teacher,
            student,
            next_token.token,
            "teacher",
            approved_by_hod=True,
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("Could not send the Student Invoice email to the instructor")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email to the instructor. Check the SMTP settings and try again.",
        )
    # The normal instructor email is the urgent one when is_urgent is already
    # true, so no second email is sent here.
    _send_student_status_email(db, application, "hod_approved")
    return ActionResponse(
        message=f"Application approved and sent to {teacher.name} by email.",
        status=STATUS_PENDING_INSTRUCTOR,
    )


def _approve_at_instructor(db: Session, application: Application) -> ActionResponse:
    _invalidate_tokens(db, application.id, ["teacher"])
    application.status = STATUS_APPROVED
    application.approved_by_instructor = application.teacher_id
    application.updated_at = utc_now()
    db.commit()
    _send_student_status_email(db, application, "approved")
    return ActionResponse(
        message="Application approved. The student can now see the Approved status.",
        status=STATUS_APPROVED,
    )


def _reject_application(
    db: Session,
    application: Application,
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
    application.status = STATUS_REJECTED
    application.rejection_note = clean_note[:500]
    application.rejected_by = rejected_by_id
    application.updated_at = utc_now()
    _invalidate_tokens(db, application.id)
    db.commit()
    _send_student_status_email(
        db,
        application,
        "rejected",
        rejection_note=application.rejection_note,
        rejected_by_id=rejected_by_id,
        rejected_by_role=rejected_by_role,
    )
    return ActionResponse(
        message="Application rejected. The student can now see your note.",
        status=STATUS_REJECTED,
    )


# ---------------------------------------------------------------------------
# Public token operations (no login) for Student Invoice
# ---------------------------------------------------------------------------

def _resolve_token(
    db: Session, token_value: str
) -> Tuple[Optional[ApplicationToken], Optional[Application], str]:
    record = (
        db.query(ApplicationToken).filter(ApplicationToken.token == token_value).first()
    )
    if record is None or record.step == "download":
        return None, None, "This action link is not valid."
    if record.used:
        return None, None, "This link has already been used."
    if _as_utc(record.expires_at) < datetime.now(timezone.utc):
        record.used = True
        db.commit()
        return None, None, "This link has expired."
    application = db.get(Application, record.application_id)
    if application is None:
        return None, None, "This action link is not valid."
    expected_status = (
        STATUS_PENDING_HOD if record.step == "hod" else STATUS_PENDING_INSTRUCTOR
    )
    if application.status != expected_status:
        return (
            None,
            None,
            f"This link is no longer valid. The application is already {application.status}.",
        )
    return record, application, ""


def get_action_info(db: Session, token_value: str) -> ActionInfoOut:
    record, application, message = _resolve_token(db, token_value)
    if record is None or application is None:
        return ActionInfoOut(valid=False, message=message, step=None, application=None)
    return ActionInfoOut(
        valid=True,
        message="Use the buttons below to approve or reject this application.",
        step=record.step,
        request_type="invoice",
        item=serialize_application_item(db, application),
        application=serialize_application(db, application),
    )


def approve_application(db: Session, token_value: str) -> ActionResponse:
    record, application, message = _resolve_token(db, token_value)
    if record is None or application is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)

    record.used = True
    db.flush()

    if record.step == "hod":
        return _approve_at_hod(db, application)
    return _approve_at_instructor(db, application)


def reject_application(db: Session, token_value: str, note: Optional[str]) -> ActionResponse:
    record, application, message = _resolve_token(db, token_value)
    if record is None or application is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)

    record.used = True
    db.flush()
    rejected_by_id = (
        application.recipient_id if record.step == "hod" else application.teacher_id
    )
    rejected_by_role = "HOD" if record.step == "hod" else "Instructor"
    return _reject_application(
        db,
        application,
        note,
        rejected_by_id=rejected_by_id,
        rejected_by_role=rejected_by_role,
    )


# ---------------------------------------------------------------------------
# Logged-in approver operations (HOD and instructor pages) for invoices
# ---------------------------------------------------------------------------

def list_approver_applications(db: Session, current_user: User) -> List[ApplicationOut]:
    instructor, _role = ensure_approver(db, current_user)
    query = db.query(Application).filter(
        (Application.recipient_id == instructor.id)
        | (Application.teacher_id == instructor.id)
    )
    rows = query.order_by(Application.created_at.desc()).all()
    return [serialize_application(db, row) for row in rows]


def _check_approver_stage(
    application: Application, instructor: Instructor, role: str
) -> str:
    """Verify the approver owns the current step. Return 'hod' or 'teacher'.

    The check uses the assignment, so a faculty member who is both HOD and
    supervisor can act in both roles.
    """
    if application.status == STATUS_PENDING_HOD:
        if application.recipient_id != instructor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This application is not addressed to you.",
            )
        return "hod"
    if application.status == STATUS_PENDING_INSTRUCTOR:
        if application.teacher_id != instructor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This application is not assigned to you.",
            )
        return "teacher"
    if application.recipient_id == instructor.id or application.teacher_id == instructor.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This application is already {application.status}.",
        )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="This application is not addressed to you.",
    )


def approve_application_as_user(
    db: Session, application_id: int, current_user: User
) -> ActionResponse:
    instructor, role = ensure_approver(db, current_user)
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    step = _check_approver_stage(application, instructor, role)
    if step == "hod":
        _invalidate_tokens(db, application.id, ["hod"])
        return _approve_at_hod(db, application)
    return _approve_at_instructor(db, application)


def reject_application_as_user(
    db: Session, application_id: int, current_user: User, note: Optional[str]
) -> ActionResponse:
    instructor, role = ensure_approver(db, current_user)
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    step = _check_approver_stage(application, instructor, role)
    rejected_by_id = (
        application.recipient_id if step == "hod" else application.teacher_id
    )
    rejected_by_role = "HOD" if step == "hod" else "Instructor"
    return _reject_application(
        db,
        application,
        note,
        rejected_by_id=rejected_by_id,
        rejected_by_role=rejected_by_role,
    )


def resend_application_email(
    db: Session, application_id: int, current_user: User
) -> ActionResponse:
    """Send a new single-use link to the approver for the current pending step."""
    instructor, role = ensure_approver(db, current_user)
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    step = _check_approver_stage(application, instructor, role)

    student = db.get(User, application.student_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The student for this application was not found.",
        )

    try:
        # Old links stop working after a resend. Only the new link is valid.
        _invalidate_tokens(db, application.id, [step])
        token = _new_token(db, application.id, step)
        application.updated_at = utc_now()
        db.flush()
        _send_approval_request(
            db,
            application,
            instructor,
            student,
            token.token,
            step,
            approved_by_hod=(
                step == "teacher"
                and (application.route or ROUTE_HOD_THEN_INSTRUCTOR)
                == ROUTE_HOD_THEN_INSTRUCTOR
            ),
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("Could not resend the Student Invoice email")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email. Check the SMTP settings and try again.",
        )
    return ActionResponse(
        message=f"Email resent to {instructor.email}.",
        status=application.status,
    )


# ---------------------------------------------------------------------------
# HOD urgent actions for invoices
# ---------------------------------------------------------------------------

def _clean_urgency_reason(reason: Optional[str]) -> str:
    clean = (reason or "").strip()
    if not clean:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=URGENCY_REQUIRED_MESSAGE
        )
    if len(clean) > MAX_URGENCY_REASON:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=URGENCY_TOO_LONG_MESSAGE
        )
    return clean


def _ensure_hod_actor(db: Session, current_user: User) -> Instructor:
    """Return the linked instructor row for an HOD account. Other roles get 403."""
    instructor, role = ensure_approver(db, current_user)
    if role != "hod":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is for HOD accounts only.",
        )
    return instructor


def mark_urgent_as_hod(
    db: Session,
    application_id: int,
    current_user: User,
    reason: Optional[str],
) -> ActionResponse:
    """HOD marks a pending application as urgent with a required reason."""
    instructor = _ensure_hod_actor(db, current_user)
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )
    if application.recipient_id != instructor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This application is not addressed to you.",
        )
    if application.status != STATUS_PENDING_HOD:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"This application is already {application.status}. "
                "Urgent can be marked only while the HOD step is pending."
            ),
        )
    clean_reason = _clean_urgency_reason(reason)
    application.is_urgent = True
    application.urgency_reason = clean_reason
    application.updated_at = utc_now()
    db.commit()
    return ActionResponse(
        message="Application marked as urgent.",
        status=application.status,
    )


def send_urgent_to_instructor(
    db: Session,
    application_id: int,
    current_user: User,
    reason: Optional[str] = None,
) -> ActionResponse:
    """HOD sends a new URGENT email to the instructor after HOD approval.

    Allowed only when the HOD step is approved and the instructor step is still
    pending. Old instructor links stop working after the new email is sent.
    """
    instructor = _ensure_hod_actor(db, current_user)
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )
    if application.recipient_id != instructor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This application is not addressed to you.",
        )
    route = application.route or ROUTE_HOD_THEN_INSTRUCTOR
    if route != ROUTE_HOD_THEN_INSTRUCTOR:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only HOD then Instructor applications can be sent urgently to the instructor.",
        )
    if (
        application.status != STATUS_PENDING_INSTRUCTOR
        or application.approved_by_hod != instructor.id
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Approve the HOD step first. An urgent email to the instructor is "
                "allowed only after HOD approval and while the instructor step is pending."
            ),
        )
    if application.is_urgent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This application is already marked urgent for the instructor.",
        )
    teacher = (
        db.get(Instructor, application.teacher_id) if application.teacher_id else None
    )
    student = db.get(User, application.student_id)
    if teacher is None or student is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The instructor or student for this application was not found.",
        )
    if not has_email(teacher):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=FACULTY_NO_EMAIL_MESSAGE
        )
    clean_reason = _clean_urgency_reason(reason)
    try:
        # The new urgent email holds the only valid instructor link.
        _invalidate_tokens(db, application.id, ["teacher"])
        token = _new_token(db, application.id, "teacher")
        application.is_urgent = True
        application.urgency_reason = clean_reason
        application.updated_at = utc_now()
        db.flush()
        _send_approval_request(
            db,
            application,
            teacher,
            student,
            token.token,
            "teacher",
            approved_by_hod=True,
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("Could not send the urgent Student Invoice email to the instructor")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Could not send the urgent email to the instructor. "
                "Check the SMTP settings and try again."
            ),
        )
    return ActionResponse(
        message=f"Urgent email sent to {teacher.name}.",
        status=application.status,
    )


def resolve_download_token(
    db: Session, token_value: str
) -> Tuple[Optional[Application], Optional[str], str]:
    """Resolve a single-use file download token. Return (application, path, message)."""
    record = (
        db.query(ApplicationToken)
        .filter(
            ApplicationToken.token == token_value,
            ApplicationToken.step == "download",
        )
        .first()
    )
    if record is None:
        return None, None, "This download link is not valid."
    if record.used:
        return None, None, "This download link has already been used."
    if _as_utc(record.expires_at) < datetime.now(timezone.utc):
        record.used = True
        db.commit()
        return None, None, "This download link has expired."
    application = db.get(Application, record.application_id)
    if application is None:
        return None, None, "This download link is not valid."
    path = resolve_file_path(application)
    if not path.exists():
        return None, None, "The uploaded file was not found."
    record.used = True
    db.commit()
    return application, str(path), ""
