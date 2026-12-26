"""Researcher dashboard metrics aggregated from persisted database records."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.invoices import Application, SupervisorRequest
from app.models.research import Notification, PaperAnalysis, Project, Report, User
from app.schemas.research import DashboardSummaryOut
from app.services.corpus_helper import build_reference_corpus, serialize_project


router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryOut)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryOut:
    """Return real researcher statistics, average scores, deadlines, and recent activities."""
    user_projects = (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.updated_at.desc())
        .all()
    )
    analyzed = [p for p in user_projects if p.novelty_score is not None]
    pending_reviews = sum(1 for p in user_projects if (p.review_status or "pending") in ("pending", "in_review"))
    approved_projects = sum(1 for p in user_projects if p.review_status == "approved" or p.status == "approved")
    revision_requests = sum(1 for p in user_projects if p.review_status == "revision_requested" or p.status == "revision_requested")
    completed_projects = sum(1 for p in user_projects if p.status == "completed")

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
    reports = (
        db.query(Report)
        .filter(Report.user_id == current_user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    corpus_size = len(build_reference_corpus(db, user_id=current_user.id))
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )
    pending_invoices = (
        db.query(Application)
        .filter(Application.student_id == current_user.id, Application.status.like("Pending%"))
        .count()
    )
    pending_sup = (
        db.query(SupervisorRequest)
        .filter(SupervisorRequest.student_id == current_user.id, SupervisorRequest.status.like("Pending%"))
        .count()
    )

    recent_reports = [
        {
            "id": r.id,
            "project_id": r.project_id,
            "title": r.title,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in reports[:5]
    ]
    upcoming_deadlines = [
        {
            "project_id": p.id,
            "title": p.title,
            "deadline": p.deadline,
            "status": p.status,
        }
        for p in user_projects
        if p.deadline
    ][:5]

    recent_notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )
    recent_activities = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "link": n.link,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in recent_notifs
    ]
    if not recent_activities and user_projects:
        for p in user_projects[:4]:
            recent_activities.append(
                {
                    "id": f"proj-{p.id}",
                    "title": f"Proposal: {p.title}",
                    "message": f"Status is {p.status} · Domain: {p.domain}",
                    "category": "proposal",
                    "link": f"/projects/{p.id}",
                    "created_at": p.updated_at.isoformat() if p.updated_at else None,
                }
            )

    return DashboardSummaryOut(
        total_projects=len(user_projects),
        analyzed_projects=len(analyzed),
        pending_reviews=pending_reviews,
        approved_projects=approved_projects,
        revision_requests=revision_requests,
        completed_projects=completed_projects,
        total_papers=total_papers,
        total_reports=len(reports),
        corpus_size=corpus_size,
        unread_notifications=unread_notifications,
        pending_invoices=pending_invoices,
        pending_supervisor_requests=pending_sup,
        average_novelty_score=avg_novelty,
        average_duplication_score=avg_dup,
        average_clarity_score=avg_clarity,
        recent_projects=[serialize_project(p, owner_name=current_user.full_name) for p in user_projects[:5]],
        recent_reports=recent_reports,
        upcoming_deadlines=upcoming_deadlines,
        recent_activities=recent_activities,
    )
