"""Unified approval panel endpoints for HOD and instructor accounts.

The panel lists only items addressed to the signed-in approver and waiting for
that person: Student Invoice applications, FYP supervisor requests, and
Research supervisor requests.
"""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import User
from app.schemas.approvals import ApprovalCountsOut, ApprovalItemOut
from app.schemas.invoices import ActionResponse, RejectRequest
from app.services import approval_service


router = APIRouter(prefix="/api/v1/approvals", tags=["Approvals"])


@router.get("/pending", response_model=List[ApprovalItemOut])
def list_waiting_items(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ApprovalItemOut]:
    """List items waiting for the signed-in HOD or instructor."""
    return approval_service.list_waiting_items(db, current_user)


@router.get("/counts", response_model=ApprovalCountsOut)
def get_approver_counts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApprovalCountsOut:
    """Count requests waiting for, approved by, and rejected by this approver."""
    return approval_service.get_approver_counts(db, current_user)


@router.post("/{request_type}/{request_id}/approve", response_model=ActionResponse)
def approve_request(
    request_type: str,
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Approve a Student Invoice, FYP supervisor, or Research supervisor request."""
    return approval_service.approve_request(db, request_type, request_id, current_user)


@router.post("/{request_type}/{request_id}/reject", response_model=ActionResponse)
def reject_request(
    request_type: str,
    request_id: int,
    payload: RejectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Reject a request with a required note."""
    return approval_service.reject_request(
        db, request_type, request_id, current_user, payload.note
    )


@router.post("/{request_type}/{request_id}/resend", response_model=ActionResponse)
def resend_request_email(
    request_type: str,
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Resend the approval email for the current waiting step."""
    return approval_service.resend_request_email(
        db, request_type, request_id, current_user
    )
