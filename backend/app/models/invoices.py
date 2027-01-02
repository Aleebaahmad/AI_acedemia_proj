"""ORM models for approvals (instructors, applications, tokens, supervisor requests).

Approval requests have three kinds:
- Student Invoice applications (table applications)
- FYP supervisor requests (table supervisor_requests, request_type='fyp')
- Research supervisor requests (table supervisor_requests, request_type='research')
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Instructor(Base):
    """Faculty directory record. role is 'hod' or 'teacher'.

    user_id links a login account to this directory row. instructor_type is
    'supervisor' (can be picked as Supervisor or Co-supervisor) or
    'co_supervisor' (can only be picked as Co-supervisor). email is optional
    until an administrator adds it.
    """

    __tablename__ = "instructors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    role: Mapped[str] = mapped_column(String(30), default="teacher", nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    instructor_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    designation: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    area_of_interest: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Application(Base):
    """Student Invoice document and its approval state.

    route is 'hod_then_instructor', 'hod_only', or 'instructor_only'.
    recipient_id is the HOD when the route needs a HOD. teacher_id is the
    instructor when the route needs an instructor.
    """

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    route: Mapped[str] = mapped_column(
        String(30), default="hod_then_instructor", nullable=False
    )
    recipient_name: Mapped[str] = mapped_column(String(150), nullable=False)
    recipient_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    teacher_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_urgent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    urgency_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Pending at HOD", nullable=False)
    rejection_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by_hod: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_instructor: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    rejected_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class ApplicationToken(Base):
    """Single-use, expiring token for one step of an application.

    step is 'hod', 'teacher', or 'download'.
    """

    __tablename__ = "application_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("applications.id", ondelete="CASCADE"), index=True, nullable=False
    )
    step: Mapped[str] = mapped_column(String(20), nullable=False)
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SupervisorRequest(Base):
    """FYP or Research supervisor request with optional HOD approval step.

    request_type is 'fyp' or 'research'. route is 'instructor_only' or
    'hod_then_instructor'. The supervisor is stored in instructor_id.
    """

    __tablename__ = "supervisor_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True
    )
    request_type: Mapped[str] = mapped_column(String(20), nullable=False)
    route: Mapped[str] = mapped_column(
        String(30), default="instructor_only", nullable=False
    )
    instructor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=False
    )
    co_supervisor_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    file_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    hod_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(
        String(40), default="Pending at Instructor", nullable=False
    )
    rejection_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by_hod: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_instructor: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_co_supervisor: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    rejected_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class ResearchRequest(Base):
    """Direct research request email sent from a student to a faculty member.

    status is 'sent' or 'failed'. sent_at is None while failed.
    """

    __tablename__ = "research_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    faculty_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    topic_note: Mapped[str] = mapped_column(Text, nullable=False)
    email_subject: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    email_body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="failed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SupervisorRequestToken(Base):
    """Single-use, expiring approval token for one step of a supervisor request."""

    __tablename__ = "supervisor_request_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("supervisor_requests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    step: Mapped[str] = mapped_column(String(20), nullable=False)  # "hod" or "teacher"
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
