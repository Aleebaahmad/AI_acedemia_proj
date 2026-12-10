"""Researcher feedback submission and retrieval endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import Feedback, Project, User
from app.schemas.research import FeedbackCreate, FeedbackOut
from app.services.sentiment_engine import analyze_student_feedback


router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])


@router.get("/analytics")
def feedback_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return aggregate sentiment and aspect insights from the caller's feedback."""
    rows = (
        db.query(Feedback)
        .filter(Feedback.user_id == current_user.id)
        .order_by(Feedback.created_at.desc())
        .all()
    )
    if not rows:
        return {
            "feedback_count": 0,
            "summary": "No feedback has been submitted yet.",
            "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0},
            "aspect_distribution": {},
            "critical_alerts": [],
        }

    analyzed = [analyze_student_feedback(item.comment) for item in rows]
    sentiment_distribution = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
    aspect_distribution = {}
    critical_alerts = []
    for item in analyzed:
        sentiment_distribution[item["overall_sentiment"]] = sentiment_distribution.get(item["overall_sentiment"], 0) + 1
        for aspect, details in item["aspects"].items():
            bucket = aspect_distribution.setdefault(aspect, {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0})
            bucket[details["sentiment"]] = bucket.get(details["sentiment"], 0) + 1
        if item["alert"]:
            critical_alerts.append(item["alert"])

    positive = sentiment_distribution["positive"]
    negative = sentiment_distribution["negative"]
    if positive > negative:
        summary = "Most recent feedback is positive overall."
    elif negative > positive:
        summary = "Most recent feedback is negative overall; recurring concerns need review."
    else:
        summary = "Feedback is mixed or neutral overall."

    return {
        "feedback_count": len(rows),
        "summary": summary,
        "sentiment_distribution": sentiment_distribution,
        "aspect_distribution": aspect_distribution,
        "critical_alerts": list(dict.fromkeys(critical_alerts)),
    }


@router.get("", response_model=List[FeedbackOut])
def list_feedback(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FeedbackOut]:
    """List feedback entries created by the authenticated researcher."""
    rows = (
        db.query(Feedback)
        .filter(Feedback.user_id == current_user.id)
        .order_by(Feedback.created_at.desc())
        .all()
    )
    return [FeedbackOut.model_validate(item) for item in rows]


@router.post("", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackOut:
    """Persist researcher or advisor feedback."""
    if payload.project_id is not None:
        proj = (
            db.query(Project)
            .filter(Project.id == payload.project_id, Project.user_id == current_user.id)
            .first()
        )
        if proj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced project not found.",
            )

    item = Feedback(
        user_id=current_user.id,
        project_id=payload.project_id,
        category=payload.category,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return FeedbackOut.model_validate(item)
