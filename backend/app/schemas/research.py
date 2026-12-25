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
    role: str
    auth_provider: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AuthConfigOut(BaseModel):
    local_auth_enabled: bool = True
    supabase_enabled: bool = False
    database_backend: str


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=255)
    domain: str = Field(..., min_length=2, max_length=120)
    abstract: str = Field(..., min_length=20, max_length=10000)
    problem_statement: str = Field(..., min_length=15, max_length=8000)
    methodology: Optional[str] = Field(default=None, max_length=8000)
    keywords: Optional[str] = Field(default=None, max_length=500)


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=4, max_length=255)
    domain: Optional[str] = Field(default=None, min_length=2, max_length=120)
    abstract: Optional[str] = Field(default=None, min_length=20, max_length=10000)
    problem_statement: Optional[str] = Field(default=None, min_length=15, max_length=8000)
    methodology: Optional[str] = Field(default=None, max_length=8000)
    keywords: Optional[str] = Field(default=None, max_length=500)
    status: Optional[str] = Field(default=None, pattern="^(draft|submitted|analyzed|completed)$")


class ProjectOut(BaseModel):
    id: int
    user_id: str
    title: str
    domain: str
    abstract: str
    problem_statement: str
    methodology: Optional[str] = None
    keywords: Optional[str] = None
    status: str
    novelty_score: Optional[float] = None
    duplication_score: Optional[float] = None
    clarity_score: Optional[float] = None
    analysis_summary: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class QuickAnalysisRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=255)
    domain: str = Field(..., min_length=2, max_length=120)
    abstract: str = Field(..., min_length=20, max_length=10000)
    problem_statement: str = Field(..., min_length=15, max_length=8000)
    methodology: Optional[str] = Field(default=None, max_length=8000)
    keywords: Optional[str] = Field(default=None, max_length=500)


class FeedbackCreate(BaseModel):
    project_id: Optional[int] = None
    category: str = Field(
        default="general",
        pattern="^(general|supervisor|topic|workload|facilities|novelty|duplication|paper|ui)$",
    )
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=3, max_length=2000)


class FeedbackOut(BaseModel):
    id: int
    user_id: str
    project_id: Optional[int] = None
    category: str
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
    total_papers: int
    total_reports: int
    corpus_size: int
    average_novelty_score: Optional[float] = None
    average_duplication_score: Optional[float] = None
    average_clarity_score: Optional[float] = None
    recent_projects: List[ProjectOut]


class RoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(student|hod|instructor|supervisor|coordinator|administrator)$")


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
