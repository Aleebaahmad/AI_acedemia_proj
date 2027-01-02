"""Shared corpus assembly, full idea analysis pipeline, and ORM-to-schema serializers."""

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.research import PaperAnalysis, Project, Report, ResearchRecord, User
from app.schemas.research import PaperAnalysisOut, ProjectOut, ReportOut
from app.services.duplication_engine import analyze_duplication, load_local_dataset_records
from app.services.novelty_engine import analyze_novelty
from app.services.sentiment_engine import analyze_academic_quality


def build_reference_corpus(
    db: Session,
    exclude_project_id: Optional[int] = None,
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Collect the caller's database projects, approved public repository projects, imported records, and dataset/."""
    query = db.query(Project)
    if user_id is not None:
        query = query.filter(or_(Project.user_id == user_id, Project.is_public_repository.is_(True)))
    else:
        query = query.filter(Project.is_public_repository.is_(True))
    if exclude_project_id is not None:
        query = query.filter(Project.id != exclude_project_id)

    db_items = [
        {
            "id": proj.id,
            "title": proj.title,
            "domain": proj.domain,
            "text": " ".join(
                part
                for part in [
                    proj.abstract,
                    proj.problem_statement,
                    proj.objectives or "",
                    proj.proposed_solution or "",
                    proj.methodology or "",
                    proj.keywords or "",
                ]
                if part
            ),
            "source": f"project#{proj.id}",
        }
        for proj in query.all()
    ]
    external_items = [
        {
            "id": f"research-record#{record.id}",
            "title": record.title,
            "domain": record.publication or record.source,
            "text": " ".join(part for part in [record.title, record.abstract, record.publication] if part),
            "source": f"{record.source}:{record.external_id}",
        }
        for record in db.query(ResearchRecord).all()
    ]
    return db_items + external_items + load_local_dataset_records()


def run_full_project_analysis(
    db: Session,
    user_id: str,
    title: str,
    domain: str,
    abstract: str,
    problem_statement: str,
    methodology: Optional[str],
    keywords: Optional[str],
    exclude_project_id: Optional[int] = None,
    objectives: Optional[str] = None,
    proposed_solution: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute duplication, novelty, and academic clarity analysis against the real corpus."""
    corpus = build_reference_corpus(db, exclude_project_id=exclude_project_id, user_id=user_id)
    combined_text = " ".join(
        part
        for part in [
            domain,
            abstract,
            problem_statement,
            objectives or "",
            proposed_solution or "",
            methodology or "",
            keywords or "",
        ]
        if part
    )
    duplication = analyze_duplication(title, combined_text, corpus)
    novelty = analyze_novelty(
        title,
        domain,
        abstract,
        problem_statement,
        methodology,
        duplication,
        objectives=objectives,
        proposed_solution=proposed_solution,
    )
    quality = analyze_academic_quality(combined_text, title=title)
    return {
        "duplication": duplication,
        "novelty": novelty,
        "quality": quality,
    }


def serialize_project(
    proj: Project,
    owner_name: Optional[str] = None,
    supervisor_name: Optional[str] = None,
    co_supervisor_name: Optional[str] = None,
) -> ProjectOut:
    """Convert a Project ORM row to ProjectOut with parsed JSON summary."""
    summary_dict: Optional[Dict[str, Any]] = None
    if proj.analysis_summary:
        try:
            summary_dict = json.loads(proj.analysis_summary)
        except json.JSONDecodeError:
            summary_dict = None

    return ProjectOut(
        id=proj.id,
        user_id=proj.user_id,
        title=proj.title,
        domain=proj.domain,
        department=getattr(proj, "department", None),
        academic_year=getattr(proj, "academic_year", None),
        abstract=proj.abstract,
        problem_statement=proj.problem_statement,
        objectives=getattr(proj, "objectives", None),
        proposed_solution=getattr(proj, "proposed_solution", None),
        methodology=proj.methodology,
        limitations=getattr(proj, "limitations", None),
        keywords=proj.keywords,
        status=proj.status,
        review_status=getattr(proj, "review_status", "pending") or "pending",
        supervisor_id=getattr(proj, "supervisor_id", None),
        supervisor_name=supervisor_name,
        co_supervisor_id=getattr(proj, "co_supervisor_id", None),
        co_supervisor_name=co_supervisor_name,
        is_public_repository=bool(getattr(proj, "is_public_repository", False)),
        deadline=getattr(proj, "deadline", None),
        progress_percent=int(getattr(proj, "progress_percent", 0) or 0),
        version=int(getattr(proj, "version", 1) or 1),
        novelty_score=proj.novelty_score,
        duplication_score=proj.duplication_score,
        clarity_score=proj.clarity_score,
        analysis_summary=summary_dict,
        owner_name=owner_name,
        created_at=proj.created_at,
        updated_at=proj.updated_at,
    )


def serialize_paper(paper: PaperAnalysis) -> PaperAnalysisOut:
    """Convert a PaperAnalysis ORM row to PaperAnalysisOut."""
    return PaperAnalysisOut(
        id=paper.id,
        user_id=paper.user_id,
        project_id=paper.project_id,
        filename=paper.filename,
        file_type=paper.file_type,
        word_count=paper.word_count,
        page_count=paper.page_count,
        detected_sections=json.loads(paper.detected_sections or "[]"),
        top_keywords=json.loads(paper.top_keywords or "[]"),
        duplication_score=paper.duplication_score,
        matched_projects=json.loads(paper.matched_projects or "[]"),
        summary_notes=json.loads(paper.summary_notes or "{}"),
        created_at=paper.created_at,
    )


def serialize_report(report: Report) -> ReportOut:
    """Convert a Report ORM row to ReportOut."""
    return ReportOut(
        id=report.id,
        user_id=report.user_id,
        project_id=report.project_id,
        title=report.title,
        report_markdown=report.report_markdown,
        report_data=json.loads(report.report_data or "{}"),
        created_at=report.created_at,
    )
