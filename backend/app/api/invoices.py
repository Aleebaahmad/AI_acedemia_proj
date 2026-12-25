"""Student Invoice endpoints.

Students upload and list applications. HOD and instructor accounts list their
pending applications and approve, reject, or resend email from the app.
Email approval links use public single-use tokens.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import User
from app.schemas.invoices import ActionInfoOut, ActionResponse, ApplicationOut, RejectRequest
from app.services import invoice_service


router = APIRouter(prefix="/api/v1/invoices", tags=["Student Invoice"])


@router.get("", response_model=List[ApplicationOut])
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ApplicationOut]:
    """List applications submitted by the signed-in student."""
    return invoice_service.list_applications(db, current_user)


@router.post("/submit", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def submit_application(
    file: UploadFile = File(...),
    teacher_name: Optional[str] = Form(default=None),
    note: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    """Upload a .docx or .pdf application and email the HOD."""
    content = await file.read(invoice_service.MAX_FILE_BYTES + 1)
    return invoice_service.submit_application(
        db=db,
        current_user=current_user,
        filename=file.filename,
        content=content,
        teacher_name=teacher_name,
        note=note,
    )


@router.get("/pending", response_model=List[ApplicationOut])
def list_approver_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ApplicationOut]:
    """List applications for the signed-in HOD or instructor."""
    return invoice_service.list_approver_applications(db, current_user)


@router.post("/applications/{application_id}/approve", response_model=ActionResponse)
def approve_application_as_user(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Approve the application from the HOD or instructor page."""
    return invoice_service.approve_application_as_user(db, application_id, current_user)


@router.post("/applications/{application_id}/reject", response_model=ActionResponse)
def reject_application_as_user(
    application_id: int,
    payload: RejectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Reject the application with a required note from the approver page."""
    return invoice_service.reject_application_as_user(
        db, application_id, current_user, payload.note
    )


@router.post("/applications/{application_id}/resend", response_model=ActionResponse)
def resend_application_email(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Send a new approval link to the signed-in HOD or instructor."""
    return invoice_service.resend_application_email(db, application_id, current_user)


@router.get("/action/{token}", response_model=ActionInfoOut)
def get_action_info(
    token: str,
    db: Session = Depends(get_db),
) -> ActionInfoOut:
    """Show the application behind an approval link. No login is needed."""
    return invoice_service.get_action_info(db, token)


@router.post("/action/{token}/approve", response_model=ActionResponse)
def approve_application(
    token: str,
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Approve the application for this step. HOD approval sends a new link to the instructor."""
    return invoice_service.approve_application(db, token)


@router.post("/action/{token}/reject", response_model=ActionResponse)
def reject_application(
    token: str,
    payload: RejectRequest,
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Reject the application and save the required rejection note."""
    return invoice_service.reject_application(db, token, payload.note)
