"""Researcher dashboard metrics aggregated from persisted database records."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import PaperAnalysis, Project, Report, User
from app.schemas.research import DashboardSummaryOut
from app.services.corpus_helper import build_reference_corpus, serialize_project


router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryOut)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryOut:
    """Return real researcher statistics, average scores, and recent projects."""
    user_projects = (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.updated_at.desc())
        .all()
    )
    analyzed = [p for p in user_projects if p.novelty_score is not None]

    avg_novelty = (
        round(sum(p.novelty_score for p in analyzed if p.novelty_score is not None) / len(analyzed), 2)
        if analyzed
        else None
    )
    avg_dup = (
        round(sum(p.duplication_score for p in analyzed if p.duplication_score is not None) / len(analyzed), 2)
        if analyzed
        else None
    )
    avg_clarity = (
        round(sum(p.clarity_score for p in analyzed if p.clarity_score is not None) / len(analyzed), 2)
        if analyzed
        else None
    )

    total_papers = db.query(PaperAnalysis).filter(PaperAnalysis.user_id == current_user.id).count()
    total_reports = db.query(Report).filter(Report.user_id == current_user.id).count()
    corpus_size = len(build_reference_corpus(db, user_id=current_user.id))

    return DashboardSummaryOut(
        total_projects=len(user_projects),
        analyzed_projects=len(analyzed),
        total_papers=total_papers,
        total_reports=total_reports,
        corpus_size=corpus_size,
        average_novelty_score=avg_novelty,
        average_duplication_score=avg_dup,
        average_clarity_score=avg_clarity,
        recent_projects=[serialize_project(p) for p in user_projects[:5]],
    )
