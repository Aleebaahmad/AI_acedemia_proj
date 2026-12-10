"""Real-time research idea analysis endpoint (duplication, novelty, clarity)."""

from typing import Any, Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import User
from app.schemas.research import QuickAnalysisRequest
from app.services.corpus_helper import run_full_project_analysis


router = APIRouter(prefix="/api/v1/analysis", tags=["AI Analysis"])


@router.post("/quick")
def run_quick_analysis(
    payload: QuickAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Analyze a research idea draft against the real corpus without creating a project."""
    _ = current_user
    return run_full_project_analysis(
        db=db,
        user_id=current_user.id,
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        abstract=payload.abstract.strip(),
        problem_statement=payload.problem_statement.strip(),
        methodology=payload.methodology.strip() if payload.methodology else None,
        keywords=payload.keywords.strip() if payload.keywords else None,
    )
