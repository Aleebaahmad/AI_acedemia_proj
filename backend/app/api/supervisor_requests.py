"""Student endpoints for FYP and Research supervisor requests."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import User
from app.schemas.approvals import (
    SupervisorOptionsOut,
    SupervisorRequestCreate,
    SupervisorRequestOut,
)
from app.services import approval_service


router = APIRouter(prefix="/api/v1/supervisor-requests", tags=["Supervisor Requests"])


@router.get("/options", response_model=SupervisorOptionsOut)
def get_supervisor_options(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupervisorOptionsOut:
    """List instructors and HODs for the request forms."""
    return approval_service.get_supervisor_options(db)


@router.get("", response_model=List[SupervisorRequestOut])
def list_supervisor_requests(
    request_type: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SupervisorRequestOut]:
    """List supervisor requests submitted by the signed-in student."""
    return approval_service.list_student_supervisor_requests(
        db, current_user, request_type
    )


@router.post("", response_model=SupervisorRequestOut, status_code=status.HTTP_201_CREATED)
def create_supervisor_request(
    payload: SupervisorRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupervisorRequestOut:
    """Submit an FYP or Research supervisor request and email the approver."""
    return approval_service.submit_supervisor_request(
        db=db,
        current_user=current_user,
        request_type=payload.request_type,
        route=payload.route,
        instructor_id=payload.instructor_id,
        co_supervisor_id=payload.co_supervisor_id,
        hod_id=payload.hod_id,
        message=payload.message,
        project_id=payload.project_id,
    )
