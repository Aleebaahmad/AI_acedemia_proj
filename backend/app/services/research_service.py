"""Business logic for the Research Request module.

A student picks a faculty member from the directory, writes a short research
topic note, and sends one formal email. There is no approval link.
Each send is recorded in the research_requests table with status 'sent' or
'failed'.
"""

import logging
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.invoices import Instructor, ResearchRequest, utc_now
from app.models.research import User
from app.schemas.approvals import ResearchFacultyOut, ResearchRequestOut
from app.services import invoice_service


logger = logging.getLogger("academia_iq")

MAX_TOPIC_NOTE = 300
TOPIC_REQUIRED_MESSAGE = "Please write your research topic or interest."
TOPIC_TOO_LONG_MESSAGE = "The research topic must be 300 characters or less."
FACULTY_REQUIRED_MESSAGE = "Choose a faculty member from the list."


def _norm_role(user: User) -> str:
    return invoice_service._norm_role(user)


def ensure_student(user: User) -> None:
    if _norm_role(user) != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The Research Request page is for student accounts only.",
        )


def list_faculty_options(db: Session) -> List[ResearchFacultyOut]:
    """List all faculty in the directory. Emails stay hidden from students."""
    rows = db.query(Instructor).order_by(Instructor.name.asc()).all()
    return [
        ResearchFacultyOut(
            id=item.id,
            name=item.name,
            designation=item.designation,
            area_of_interest=item.area_of_interest,
            has_email=bool((item.email or "").strip()),
        )
        for item in rows
    ]


def build_research_email(
    student: User, faculty: Instructor, topic_note: str
) -> tuple[str, str]:
    """Return the formal email subject and body for a research request."""
    student_name = (student.full_name or "Student").strip()
    student_email = (student.email or "").strip()
    subject = f"Research Request from {student_name} — {topic_note}"
    body = (
        f"Dear {faculty.name},\n"
        "\n"
        f"I am {student_name}, a student at your department. I am interested in "
        f"research in the area of {topic_note}. I would like to request your "
        "guidance as a research supervisor.\n"
        "\n"
        f"Student\t{student_name} ({student_email})\n"
        f"Research area\t{topic_note}\n"
        "\n"
        "Please let me know if you can guide me.\n"
        "\n"
        "Regards,\n"
        f"{student_name}"
    )
    return subject, body


def serialize_research_request(
    db: Session, request: ResearchRequest
) -> ResearchRequestOut:
    faculty = db.get(Instructor, request.faculty_id) if request.faculty_id else None
    return ResearchRequestOut(
        id=request.id,
        faculty_id=request.faculty_id,
        faculty_name=faculty.name if faculty else None,
        designation=faculty.designation if faculty else None,
        area_of_interest=faculty.area_of_interest if faculty else None,
        topic_note=request.topic_note,
        email_subject=request.email_subject,
        email_body=request.email_body,
        sent_at=request.sent_at,
        status=request.status,
        created_at=request.created_at,
    )


def list_research_requests(
    db: Session, current_user: User
) -> List[ResearchRequestOut]:
    ensure_student(current_user)
    rows = (
        db.query(ResearchRequest)
        .filter(ResearchRequest.student_id == current_user.id)
        .order_by(ResearchRequest.created_at.desc())
        .all()
    )
    return [serialize_research_request(db, row) for row in rows]


def submit_research_request(
    db: Session,
    current_user: User,
    faculty_id: Optional[int],
    topic_note: Optional[str],
) -> ResearchRequestOut:
    """Send one formal research email. Record status 'sent' or 'failed'."""
    ensure_student(current_user)

    clean_topic = (topic_note or "").strip()
    if not clean_topic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=TOPIC_REQUIRED_MESSAGE
        )
    if len(clean_topic) > MAX_TOPIC_NOTE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=TOPIC_TOO_LONG_MESSAGE
        )

    faculty = db.get(Instructor, faculty_id) if faculty_id else None
    if faculty is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=FACULTY_REQUIRED_MESSAGE
        )
    if not invoice_service.has_email(faculty):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=invoice_service.FACULTY_NO_EMAIL_MESSAGE,
        )

    subject, body = build_research_email(current_user, faculty, clean_topic)
    request = ResearchRequest(
        student_id=current_user.id,
        faculty_id=faculty.id,
        topic_note=clean_topic,
        email_subject=subject,
        email_body=body,
        sent_at=None,
        status="failed",
    )
    db.add(request)
    db.flush()
    try:
        invoice_service.send_email(faculty.email, subject, body)
    except Exception:
        logger.exception(
            "Could not send the research request email to faculty %s", faculty.id
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not send the email. Check the SMTP settings and try again.",
        )
    request.status = "sent"
    request.sent_at = utc_now()
    db.commit()
    db.refresh(request)
    return serialize_research_request(db, request)
