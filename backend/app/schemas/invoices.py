"""Pydantic request and response schemas for the Student Invoice module."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.approvals import ApprovalItemOut


class ApplicationOut(BaseModel):
    id: int
    file_name: str
    route: str = "hod_then_instructor"
    route_label: str = "HOD then Instructor"
    recipient_name: str
    recipient_role: str
    hod_name: Optional[str] = None
    hod_email: Optional[str] = None
    teacher_name: Optional[str] = None
    teacher_type: Optional[str] = None
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    note: Optional[str] = None
    is_urgent: bool = False
    urgency_reason: Optional[str] = None
    status: str
    rejection_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ActionInfoOut(BaseModel):
    valid: bool
    message: str
    step: Optional[str] = None
    request_type: Optional[str] = None
    item: Optional[ApprovalItemOut] = None
    application: Optional[ApplicationOut] = None


class RejectRequest(BaseModel):
    note: str = Field(..., min_length=1, max_length=500)


class ActionResponse(BaseModel):
    message: str
    status: str
