"""Researcher feedback submission and retrieval endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import Feedback, Project, User
from app.schemas.research import FeedbackCreate, FeedbackOut


router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])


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
