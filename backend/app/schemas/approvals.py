"""Pydantic schemas for supervisor requests and the unified approval panel."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class ApprovalItemOut(BaseModel):
    """One item in the HOD / instructor Approval Requests panel."""

    request_type: str  # invoice | fyp_supervisor | research_supervisor
    type_label: str  # Student Invoice | FYP supervisor | Research supervisor
    id: int
    route: str  # hod_then_instructor | hod_only | instructor_only
    route_label: str
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    project_id: Optional[int] = None
    project_title: Optional[str] = None
    hod_name: Optional[str] = None
    hod_email: Optional[str] = None
    instructor_name: Optional[str] = None
    instructor_email: Optional[str] = None
    instructor_type: Optional[str] = None
    co_supervisor_name: Optional[str] = None
    co_supervisor_email: Optional[str] = None
    co_supervisor_type: Optional[str] = None
    message: Optional[str] = None
    is_urgent: bool = False
    urgency_reason: Optional[str] = None
    status: str
    rejection_note: Optional[str] = None
    file_name: Optional[str] = None
    has_file: bool = False
    created_at: datetime
    updated_at: datetime
    waiting_for_me: bool = False
    awaiting_instructor: bool = False
    approver_role: Optional[str] = None
    supervisor_approved: bool = False
    co_supervisor_approved: bool = False


class ApprovalCountsOut(BaseModel):
    waiting_for_me: int = 0
    approved_by_me: int = 0
    rejected_by_me: int = 0
    urgent_waiting: int = 0


class UrgentReasonRequest(BaseModel):
    reason: str = ""


class SupervisorRequestCreate(BaseModel):
    request_type: str = ""
    route: str = "instructor_only"
    supervisor_id: Optional[int] = None
    project_id: Optional[int] = None
    instructor_id: Optional[int] = None
    co_supervisor_id: Optional[int] = None
    hod_id: Optional[int] = None
    message: str = ""


class SupervisorRequestOut(BaseModel):
    id: int
    request_type: str
    type_label: str
    route: str
    route_label: str
    project_id: Optional[int] = None
    project_title: Optional[str] = None
    project_domain: Optional[str] = None
    project_abstract: Optional[str] = None
    instructor_id: Optional[int] = None
    instructor_name: Optional[str] = None
    instructor_email: Optional[str] = None
    instructor_type: Optional[str] = None
    co_supervisor_id: Optional[int] = None
    co_supervisor_name: Optional[str] = None
    co_supervisor_email: Optional[str] = None
    co_supervisor_type: Optional[str] = None
    file_name: Optional[str] = None
    hod_id: Optional[int] = None
    hod_name: Optional[str] = None
    hod_email: Optional[str] = None
    message: str
    status: str
    rejection_note: Optional[str] = None
    supervisor_approved: bool = False
    co_supervisor_approved: bool = False
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class DirectoryEntryOut(BaseModel):
    id: int
    name: str
    email: Optional[str] = None
    instructor_type: Optional[str] = None
    designation: Optional[str] = None
    area_of_interest: Optional[str] = None


class SupervisorOptionsOut(BaseModel):
    instructors: List[DirectoryEntryOut] = []
    co_supervisors: List[DirectoryEntryOut] = []
    hods: List[DirectoryEntryOut] = []


class ResearchFacultyOut(BaseModel):
    id: int
    name: str
    designation: Optional[str] = None
    area_of_interest: Optional[str] = None
    has_email: bool = False


class ResearchRequestCreate(BaseModel):
    faculty_id: Optional[int] = None
    topic_note: str = ""


class ResearchRequestOut(BaseModel):
    id: int
    faculty_id: Optional[int] = None
    faculty_name: Optional[str] = None
    designation: Optional[str] = None
    area_of_interest: Optional[str] = None
    topic_note: str
    email_subject: str
    email_body: str
    sent_at: Optional[datetime] = None
    status: str
    created_at: datetime


class FacultyOut(BaseModel):
    id: int
    name: str
    designation: Optional[str] = None
    role: str
    instructor_type: Optional[str] = None
    area_of_interest: Optional[str] = None
    email: Optional[str] = None


class FacultyEmailUpdate(BaseModel):
    email: str = ""
