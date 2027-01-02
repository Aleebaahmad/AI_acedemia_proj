"""Pydantic request and response schemas for AcademiaIQ API."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    institution: Optional[str] = Field(default=None, max_length=200)
    role: Optional[str] = Field(default="student", pattern="^(student|supervisor|coordinator|administrator)$")


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    institution: Optional[str] = None
    department: Optional[str] = None
    bio: Optional[str] = None
    research_interests: Optional[str] = None
    role: str
    secondary_roles: List[str] = Field(default_factory=list)
    is_verified: bool = True
    auth_provider: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    institution: Optional[str] = Field(default=None, max_length=200)
    department: Optional[str] = Field(default=None, max_length=150)
    bio: Optional[str] = Field(default=None, max_length=1000)
    research_interests: Optional[str] = Field(default=None, max_length=500)


class FacultyRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    institution: Optional[str] = Field(default=None, max_length=200)
    department: Optional[str] = Field(default=None, max_length=150)
    designation: Optional[str] = Field(default=None, max_length=150)
    area_of_interest: Optional[str] = Field(default=None, max_length=1000)
    role: str = Field(default="supervisor", pattern="^(supervisor|co_supervisor)$")


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)


class ResetPasswordConfirmRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


class ResetPasswordResponse(BaseModel):
    message: str
    delivery_mode: Optional[str] = None


class FacultyAccessRequestCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    institution: Optional[str] = Field(default=None, max_length=200)
    department: Optional[str] = Field(default=None, max_length=150)
    designation: Optional[str] = Field(default=None, max_length=150)
    requested_role: str = Field(
        default="supervisor",
        pattern="^(supervisor|co_supervisor|hod|instructor|coordinator)$",
    )
    justification: Optional[str] = Field(default=None, max_length=1000)


class FacultyAccessRequestOut(BaseModel):
    id: int
    full_name: str
    email: str
    institution: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    requested_role: str
    justification: Optional[str] = None
    status: str
    review_note: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FacultyAccessDecisionRequest(BaseModel):
    assigned_role: Optional[str] = Field(
        default=None,
        pattern="^(supervisor|co_supervisor|hod|instructor|coordinator|administrator)$",
    )
    note: Optional[str] = Field(default=None, max_length=500)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AuthConfigOut(BaseModel):
    local_auth_enabled: bool = True
    supabase_enabled: bool = False
    smtp_configured: bool = False
    database_backend: str


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=255)
    domain: str = Field(..., min_length=2, max_length=120)
    department: Optional[str] = Field(default=None, max_length=150)
    academic_year: Optional[str] = Field(default=None, max_length=20)
    abstract: str = Field(..., min_length=20, max_length=10000)
    problem_statement: str = Field(..., min_length=15, max_length=8000)
    objectives: Optional[str] = Field(default=None, max_length=5000)
    proposed_solution: Optional[str] = Field(default=None, max_length=8000)
    methodology: Optional[str] = Field(default=None, max_length=8000)
    limitations: Optional[str] = Field(default=None, max_length=4000)
    keywords: Optional[str] = Field(default=None, max_length=500)
    deadline: Optional[str] = Field(default=None, max_length=40)


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=4, max_length=255)
    domain: Optional[str] = Field(default=None, min_length=2, max_length=120)
    department: Optional[str] = Field(default=None, max_length=150)
    academic_year: Optional[str] = Field(default=None, max_length=20)
    abstract: Optional[str] = Field(default=None, min_length=20, max_length=10000)
    problem_statement: Optional[str] = Field(default=None, min_length=15, max_length=8000)
    objectives: Optional[str] = Field(default=None, max_length=5000)
    proposed_solution: Optional[str] = Field(default=None, max_length=8000)
    methodology: Optional[str] = Field(default=None, max_length=8000)
    limitations: Optional[str] = Field(default=None, max_length=4000)
    keywords: Optional[str] = Field(default=None, max_length=500)
    status: Optional[str] = Field(
        default=None,
        pattern="^(draft|submitted|analyzed|in_review|revision_requested|approved|development|final_submission|completed)$",
    )
    deadline: Optional[str] = Field(default=None, max_length=40)
    progress_percent: Optional[int] = Field(default=None, ge=0, le=100)
    change_note: Optional[str] = Field(default=None, max_length=255)


class ProjectOut(BaseModel):
    id: int
    user_id: str
    title: str
    domain: str
    department: Optional[str] = None
    academic_year: Optional[str] = None
    abstract: str
    problem_statement: str
    objectives: Optional[str] = None
    proposed_solution: Optional[str] = None
    methodology: Optional[str] = None
    limitations: Optional[str] = None
    keywords: Optional[str] = None
    status: str
    review_status: str = "pending"
    supervisor_id: Optional[str] = None
    supervisor_name: Optional[str] = None
    co_supervisor_id: Optional[str] = None
    co_supervisor_name: Optional[str] = None
    is_public_repository: bool = False
    deadline: Optional[str] = None
    progress_percent: int = 0
    version: int = 1
    novelty_score: Optional[float] = None
    duplication_score: Optional[float] = None
    clarity_score: Optional[float] = None
    analysis_summary: Optional[Dict[str, Any]] = None
    owner_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class QuickAnalysisRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=255)
    domain: str = Field(..., min_length=2, max_length=120)
    abstract: str = Field(..., min_length=20, max_length=10000)
    problem_statement: str = Field(..., min_length=15, max_length=8000)
    objectives: Optional[str] = Field(default=None, max_length=5000)
    proposed_solution: Optional[str] = Field(default=None, max_length=8000)
    methodology: Optional[str] = Field(default=None, max_length=8000)
    keywords: Optional[str] = Field(default=None, max_length=500)


class FeedbackCreate(BaseModel):
    project_id: Optional[int] = None
    category: str = Field(
        default="general",
        pattern="^(general|supervisor|topic|workload|facilities|novelty|duplication|paper|ui|assessment)$",
    )
    language: str = Field(default="english", pattern="^(english|roman_urdu|mixed)$")
    is_anonymous: bool = True
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=3, max_length=2000)


class FeedbackOut(BaseModel):
    id: int
    user_id: str
    project_id: Optional[int] = None
    category: str
    language: str = "english"
    is_anonymous: bool = True
    rating: int
    comment: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PaperAnalysisOut(BaseModel):
    id: int
    user_id: str
    project_id: Optional[int] = None
    filename: str
    file_type: str
    word_count: int
    page_count: int
    detected_sections: List[str]
    top_keywords: List[str]
    duplication_score: float
    matched_projects: List[Dict[str, Any]]
    summary_notes: Dict[str, Any]
    created_at: datetime


class ReportOut(BaseModel):
    id: int
    user_id: str
    project_id: int
    title: str
    report_markdown: str
    report_data: Dict[str, Any]
    created_at: datetime


class DashboardSummaryOut(BaseModel):
    total_projects: int
    analyzed_projects: int
    pending_reviews: int = 0
    approved_projects: int = 0
    revision_requests: int = 0
    completed_projects: int = 0
    total_papers: int
    total_reports: int
    corpus_size: int
    unread_notifications: int = 0
    pending_invoices: int = 0
    pending_supervisor_requests: int = 0
    average_novelty_score: Optional[float] = None
    average_duplication_score: Optional[float] = None
    average_clarity_score: Optional[float] = None
    recent_projects: List[ProjectOut]
    recent_reports: List[Dict[str, Any]] = Field(default_factory=list)
    upcoming_deadlines: List[Dict[str, Any]] = Field(default_factory=list)
    recent_activities: List[Dict[str, Any]] = Field(default_factory=list)


class RoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(student|hod|instructor|supervisor|co_supervisor|coordinator|administrator)$")
    secondary_roles: Optional[List[str]] = None


class ProposalReviewCreate(BaseModel):
    decision: str = Field(..., pattern="^(approved|revision_requested|rejected|commented)$")
    reason: str = Field(..., min_length=5, max_length=2000)
    comments: Optional[str] = Field(default=None, max_length=4000)
    publish_to_repository: Optional[bool] = None
    progress_percent: Optional[int] = Field(default=None, ge=0, le=100)


class SupervisionNoteCreate(BaseModel):
    note_type: str = Field(default="meeting", pattern="^(meeting|milestone|action|revision|update|submission)$")
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=3, max_length=4000)
    status: str = Field(default="open", pattern="^(open|completed|overdue|reviewed)$")
    due_date: Optional[str] = Field(default=None, max_length=40)


class SupervisionNoteUpdate(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(open|completed|overdue|reviewed)$")
    content: Optional[str] = Field(default=None, min_length=3, max_length=4000)
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)


class StudentProgressUpdateCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=5, max_length=4000)
    progress_percent: Optional[int] = Field(default=None, ge=0, le=100)
    update_type: str = Field(default="update", pattern="^(update|submission|revision)$")


class FacultyProgressUpdate(BaseModel):
    progress_percent: Optional[int] = Field(default=None, ge=0, le=100)
    status: Optional[str] = Field(
        default=None,
        pattern="^(submitted|analyzed|in_review|revision_requested|approved|development|final_submission|completed|rejected)$",
    )
    note: Optional[str] = Field(default=None, max_length=1000)


class SupervisionDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approve|reject)$")
    note: Optional[str] = Field(default=None, max_length=500)


class AssistantRequest(BaseModel):
    topic: str = Field(..., min_length=3, max_length=500)
    domain: Optional[str] = Field(default="", max_length=150)
    mode: str = Field(
        default="refine_topic",
        pattern="^(refine_topic|suggest_titles|improve_problem|keywords|domain_explore|paper_discovery)$",
    )
    context: Optional[str] = Field(default="", max_length=4000)
    include_external: bool = False


class ExternalSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=300)
    limit: int = Field(default=10, ge=1, le=20)
    sources: List[str] = Field(default_factory=lambda: ["semantic_scholar", "dblp"])


class ExternalImportRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    abstract: str = Field(default="", max_length=10000)
    authors: List[str] = Field(default_factory=list)
    publication: str = Field(default="", max_length=255)
    year: Optional[int] = Field(default=None, ge=0, le=2100)
    source: str = Field(..., pattern="^(semantic_scholar|dblp)$")
    external_id: str = Field(..., min_length=1, max_length=255)
    url: str = Field(default="", max_length=500)
