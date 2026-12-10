"""Automated research report generation, retrieval, and Markdown download endpoints."""

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import Feedback, PaperAnalysis, Project, Report, User
from app.schemas.research import ReportOut
from app.services.corpus_helper import run_full_project_analysis, serialize_report
from app.services.report_generator import build_project_report


router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ReportOut]:
    """List all generated research reports for the authenticated researcher."""
    rows = (
        db.query(Report)
        .filter(Report.user_id == current_user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    return [serialize_report(r) for r in rows]


@router.post("/generate/{project_id}", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportOut:
    """Generate and persist a structured research evaluation report for a project."""
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == current_user.id)
        .first()
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    if project.analysis_summary:
        analysis_summary = json.loads(project.analysis_summary)
    else:
        analysis_summary = run_full_project_analysis(
            db=db,
            user_id=current_user.id,
            title=project.title,
            domain=project.domain,
            abstract=project.abstract,
            problem_statement=project.problem_statement,
            methodology=project.methodology,
            keywords=project.keywords,
            exclude_project_id=project.id,
        )
        project.duplication_score = analysis_summary["duplication"]["duplication_score"]
        project.novelty_score = analysis_summary["novelty"]["novelty_score"]
        project.clarity_score = analysis_summary["quality"]["clarity_score"]
        project.analysis_summary = json.dumps(analysis_summary)
        project.status = "analyzed"

    papers = (
        db.query(PaperAnalysis)
        .filter(PaperAnalysis.project_id == project.id, PaperAnalysis.user_id == current_user.id)
        .all()
    )
    feedback_items = (
        db.query(Feedback)
        .filter(Feedback.project_id == project.id, Feedback.user_id == current_user.id)
        .all()
    )

    built = build_project_report(project, analysis_summary, papers, feedback_items)
    report = Report(
        user_id=current_user.id,
        project_id=project.id,
        title=built["title"],
        report_markdown=built["report_markdown"],
        report_data=json.dumps(built["report_data"]),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return serialize_report(report)


@router.get("/{report_id}/download")
def download_report_markdown(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download a persisted report as a Markdown (.md) file."""
    report = (
        db.query(Report)
        .filter(Report.id == report_id, Report.user_id == current_user.id)
        .first()
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    safe_filename = f"academia-iq-report-{report.id}.md"
    return Response(
        content=report.report_markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_filename}"'},
    )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a generated report owned by the current researcher."""
    report = (
        db.query(Report)
        .filter(Report.id == report_id, Report.user_id == current_user.id)
        .first()
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    db.delete(report)
    db.commit()
