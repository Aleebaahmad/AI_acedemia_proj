"""Business logic for the Student Invoice module.

Handles file validation, text extraction, instructor matching, token handling,
email sending (SMTP or DEV MODE console output), and approval routing.

Flow: student upload -> HOD email -> HOD approve -> instructor email ->
instructor approve or reject. Approvers can also act from their login pages.
"""

import logging
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from io import BytesIO
from typing import List, Optional, Tuple
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR, settings
from app.models.invoices import Application, ApplicationToken, Instructor, utc_now
from app.models.research import User
from app.schemas.invoices import ActionInfoOut, ActionResponse, ApplicationOut


logger = logging.getLogger("academia_iq")

UPLOAD_DIR = BASE_DIR / "uploads"
MAX_FILE_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = (".pdf", ".docx")

STATUS_PENDING_HOD = "Pending at HOD"
STATUS_PENDING_INSTRUCTOR = "Pending at Instructor"
STATUS_PENDING_TEACHER = STATUS_PENDING_INSTRUCTOR  # backward-compatible alias
STATUS_APPROVED = "Approved"
STATUS_REJECTED = "Rejected"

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
    if role not in ("hod", "instructor"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is for HOD and instructor accounts only.",
        )
    instructor = db.query(Instructor).filter(Instructor.user_id == user.id).first()
    if instructor is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is not linked to an instructor profile.",
        )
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

def _match_full_name(instructors: List[Instructor], text: str) -> Optional[Instructor]:
    """Find the instructor whose full name appears in the text (case-insensitive)."""
    normalized_text = _normalize_space(text)
    matches: List[Instructor] = []
    for instructor in instructors:
        name = _normalize_space(instructor.name)
        if name and name in normalized_text:
            matches.append(instructor)
    if not matches:
        return None
    matches.sort(key=lambda item: len(_normalize_space(item.name)), reverse=True)
    return matches[0]


def match_hod(db: Session, text: str) -> Optional[Instructor]:
    """Find the HOD whose full name appears in the document text."""
    hods = db.query(Instructor).filter(Instructor.role == "hod").all()
    return _match_full_name(hods, text)


def match_teacher(db: Session, text: str) -> Optional[Instructor]:
    """Find the instructor (supervisor or coordinator) named in the document text."""
    teachers = db.query(Instructor).filter(Instructor.role == "teacher").all()
    return _match_full_name(teachers, text)


def match_teacher_name(db: Session, teacher_name: Optional[str]) -> Optional[Instructor]:
    """Match an optional typed teacher name against the instructor directory."""
    query = _normalize_space(teacher_name)
    if not query:
        return None
    best: Optional[Instructor] = None
    teachers = db.query(Instructor).filter(Instructor.role == "teacher").all()
    for instructor in teachers:
        name = _normalize_space(instructor.name)
        if not name:
            continue
        if query in name or name in query:
            if best is None or len(name) > len(_normalize_space(best.name)):
                best = instructor
    return best


# ---------------------------------------------------------------------------
# Email sending
# ---------------------------------------------------------------------------

def build_action_url(token: str, action: str) -> str:
    base = settings.FRONTEND_URL.strip().rstrip("/") or "http://localhost:5173"
    return f"{base}/invoice-action/{token}?action={action}"


def send_email(
    to_email: str,
    subject: str,
    body: str,
    approve_url: str = "",
    reject_url: str = "",
) -> None:
    """Send an email over SMTP, or print it to the backend console in DEV MODE."""
    if not settings.smtp_configured:
        lines = [
            "",
            "=" * 72,
            "[DEV MODE] SMTP is not configured. The email was not sent.",
            f"To: {to_email}",
            f"Subject: {subject}",
        ]
        if approve_url:
            lines.append(f"Approve link: {approve_url}")
        if reject_url:
            lines.append(f"Reject link:  {reject_url}")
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
    message.set_content(body)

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
        logger.info(
            "SMTP email sent to %s from %s via %s:%s (subject: %s).",
            to_email, settings.smtp_from_address, host, port, subject,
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
    application: Application,
    recipient: Instructor,
    student: User,
    token: str,
    step: str,
    teacher_name: str,
    approved_by_hod: bool = False,
) -> None:
    approve_url = build_action_url(token, "approve")
    reject_url = build_action_url(token, "reject")
    hours = settings.INVOICE_TOKEN_EXPIRE_HOURS
    note_line = f"Student note: {application.note}\n" if application.note else ""

    if step == "hod":
        subject = f"Student Invoice: approval needed for {application.file_name}"
        body = (
            f"Dear {recipient.name},\n\n"
            f"{student.full_name} ({student.email}) submitted an application document: "
            f"{application.file_name}\n"
            f"Recipient on the document: {application.recipient_name}\n"
            f"Instructor to apply for: {teacher_name}\n"
            f"{note_line}\n"
            "Open one of the links below to approve or reject this application.\n"
            f"Approve: {approve_url}\n"
            f"Reject: {reject_url}\n\n"
            f"The link is valid for {hours} hours and works one time. "
            "After you approve, the instructor will get a new link.\n"
        )
    elif approved_by_hod:
        subject = f"Student Invoice: HOD approved {application.file_name}"
        body = (
            f"Dear {recipient.name},\n\n"
            f"The HOD approved the application document {application.file_name} from "
            f"{student.full_name} ({student.email}). The application is addressed to you "
            "as the instructor to apply for.\n"
            f"{note_line}\n"
            "Open one of the links below to approve or reject this application.\n"
            f"Approve: {approve_url}\n"
            f"Reject: {reject_url}\n\n"
            f"The link is valid for {hours} hours and works one time.\n"
        )
    else:
        subject = f"Student Invoice: approval needed for {application.file_name}"
        body = (
            f"Dear {recipient.name},\n\n"
            f"{student.full_name} ({student.email}) submitted an application document: "
            f"{application.file_name}\n"
            "The document is addressed to you.\n"
            f"{note_line}\n"
            "Open one of the links below to approve or reject this application.\n"
            f"Approve: {approve_url}\n"
            f"Reject: {reject_url}\n\n"
            f"The link is valid for {hours} hours and works one time.\n"
        )

    send_email(recipient.email, subject, body, approve_url=approve_url, reject_url=reject_url)


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

def serialize_application(db: Session, application: Application) -> ApplicationOut:
    recipient = (
        db.get(Instructor, application.recipient_id) if application.recipient_id else None
    )
    teacher = db.get(Instructor, application.teacher_id) if application.teacher_id else None
    student = db.get(User, application.student_id) if application.student_id else None
    return ApplicationOut(
        id=application.id,
        file_name=application.file_name,
        recipient_name=application.recipient_name,
        recipient_role=(recipient.role if recipient else "teacher"),
        teacher_name=(teacher.name if teacher else None),
        teacher_type=(teacher.instructor_type if teacher else None),
        student_name=(student.full_name if student else None),
        student_email=(student.email if student else None),
        note=application.note,
        status=application.status,
        rejection_note=application.rejection_note,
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
    note: Optional[str],
) -> ApplicationOut:
    ensure_student(current_user)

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
            detail="File exceeds the maximum allowed size of 10 MB.",
        )

    extracted = extract_text(safe_name, content)
    if not extracted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No text could be extracted from the file. Upload a document with readable text.",
        )

    hod = match_hod(db, extracted)
    if hod is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=HOD_NOT_FOUND_MESSAGE,
        )

    teacher = match_teacher(db, extracted)
    if teacher is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=INSTRUCTOR_NOT_FOUND_MESSAGE,
        )

    if teacher_name and teacher_name.strip():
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

    clean_note = (note or "").strip() or None

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    extension = ".pdf" if safe_name.lower().endswith(".pdf") else ".docx"
    stored_name = f"{uuid4().hex}{extension}"
    stored_path = UPLOAD_DIR / stored_name
    stored_path.write_bytes(content)

    try:
        application = Application(
            student_id=current_user.id,
            file_name=safe_name,
            file_path=f"uploads/{stored_name}",
            extracted_text=extracted,
            recipient_name=hod.name,
            recipient_id=hod.id,
            teacher_id=teacher.id,
            note=clean_note,
            status=STATUS_PENDING_HOD,
        )
        db.add(application)
        db.flush()
        token = _new_token(db, application.id, "hod")
        db.flush()
        _send_approval_request(
            application,
            hod,
            current_user,
            token.token,
            "hod",
            teacher_name=teacher.name,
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
        logger.exception("Could not send the Student Invoice email to the HOD")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email to the HOD. Check the SMTP settings and try again.",
        )


# ---------------------------------------------------------------------------
# Approval state transitions
# ---------------------------------------------------------------------------

def _approve_at_hod(db: Session, application: Application) -> ActionResponse:
    """Move an application from HOD stage to instructor stage and email the instructor."""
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
    _invalidate_tokens(db, application.id, ["hod"])
    next_token = _new_token(db, application.id, "teacher")
    application.status = STATUS_PENDING_INSTRUCTOR
    application.updated_at = utc_now()
    try:
        db.flush()
        _send_approval_request(
            application,
            teacher,
            student,
            next_token.token,
            "teacher",
            teacher_name=teacher.name,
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
    return ActionResponse(
        message=f"Application approved and sent to {teacher.name} by email.",
        status=STATUS_PENDING_INSTRUCTOR,
    )


def _approve_at_instructor(db: Session, application: Application) -> ActionResponse:
    _invalidate_tokens(db, application.id, ["teacher"])
    application.status = STATUS_APPROVED
    application.updated_at = utc_now()
    db.commit()
    return ActionResponse(
        message="Application approved. The student can now see the Approved status.",
        status=STATUS_APPROVED,
    )


def _reject_application(db: Session, application: Application, note: Optional[str]) -> ActionResponse:
    clean_note = (note or "").strip()
    if not clean_note:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please write a short rejection note.",
        )
    application.status = STATUS_REJECTED
    application.rejection_note = clean_note[:500]
    application.updated_at = utc_now()
    _invalidate_tokens(db, application.id)
    db.commit()
    return ActionResponse(
        message="Application rejected. The student can now see your note.",
        status=STATUS_REJECTED,
    )


# ---------------------------------------------------------------------------
# Public token operations (no login)
# ---------------------------------------------------------------------------

def _resolve_token(
    db: Session, token_value: str
) -> Tuple[Optional[ApplicationToken], Optional[Application], str]:
    record = (
        db.query(ApplicationToken).filter(ApplicationToken.token == token_value).first()
    )
    if record is None:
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
    return _reject_application(db, application, note)


# ---------------------------------------------------------------------------
# Logged-in approver operations (HOD and instructor pages)
# ---------------------------------------------------------------------------

def list_approver_applications(db: Session, current_user: User) -> List[ApplicationOut]:
    instructor, role = ensure_approver(db, current_user)
    query = db.query(Application)
    if role == "hod":
        query = query.filter(Application.recipient_id == instructor.id)
    else:
        query = query.filter(Application.teacher_id == instructor.id)
    rows = query.order_by(Application.created_at.desc()).all()
    return [serialize_application(db, row) for row in rows]


def _check_approver_stage(
    application: Application, instructor: Instructor, role: str
) -> str:
    """Verify the approver owns the current step. Return 'hod' or 'teacher'."""
    if role == "hod":
        if application.recipient_id != instructor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This application is not addressed to you.",
            )
        if application.status != STATUS_PENDING_HOD:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This application is not waiting for HOD approval.",
            )
        return "hod"
    if application.teacher_id != instructor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This application is not assigned to you.",
        )
    if application.status != STATUS_PENDING_INSTRUCTOR:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This application is not waiting for instructor approval.",
        )
    return "teacher"


def approve_application_as_user(
    db: Session, application_id: int, current_user: User
) -> ActionResponse:
    instructor, role = ensure_approver(db, current_user)
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    _check_approver_stage(application, instructor, role)
    if role == "hod":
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
    _check_approver_stage(application, instructor, role)
    return _reject_application(db, application, note)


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
    teacher = db.get(Instructor, application.teacher_id) if application.teacher_id else None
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
            application,
            instructor,
            student,
            token.token,
            step,
            teacher_name=(teacher.name if teacher else ""),
            approved_by_hod=(step == "teacher"),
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
