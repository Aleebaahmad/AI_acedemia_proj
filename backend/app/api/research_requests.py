"""Student endpoints for the Research Request module.

Separate from the FYP Supervisor Request module. No approval links.
"""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import User
from app.schemas.approvals import (
    ResearchFacultyOut,
    ResearchRequestCreate,
    ResearchRequestOut,
)
from app.services import research_service


router = APIRouter(prefix="/api/v1/research-requests", tags=["Research Requests"])


@router.get("/faculty", response_model=List[ResearchFacultyOut])
def list_research_faculty(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ResearchFacultyOut]:
    """List faculty names for the Research Request dropdown."""
    return research_service.list_faculty_options(db)


@router.get("", response_model=List[ResearchRequestOut])
def list_research_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ResearchRequestOut]:
    """List research requests sent by the signed-in student."""
    return research_service.list_research_requests(db, current_user)


@router.post("", response_model=ResearchRequestOut, status_code=status.HTTP_201_CREATED)
def create_research_request(
    payload: ResearchRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResearchRequestOut:
    """Send one formal research request email to a faculty member."""
    return research_service.submit_research_request(
        db=db,
        current_user=current_user,
        faculty_id=payload.faculty_id,
        topic_note=payload.topic_note,
    )
