"""Pydantic request and response schemas for the Student Invoice module."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ApplicationOut(BaseModel):
    id: int
    file_name: str
    recipient_name: str
    recipient_role: str
    teacher_name: Optional[str] = None
    teacher_type: Optional[str] = None
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    note: Optional[str] = None
    status: str
    rejection_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ActionInfoOut(BaseModel):
    valid: bool
    message: str
    step: Optional[str] = None
    application: Optional[ApplicationOut] = None


class RejectRequest(BaseModel):
    note: str = Field(..., min_length=1, max_length=500)


class ActionResponse(BaseModel):
    message: str
    status: str
