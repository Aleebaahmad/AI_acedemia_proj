"""Student Invoice endpoints.

Students upload and list applications. HOD and instructor accounts list their
pending applications and approve, reject, or resend email from the app.
Email approval links use public single-use tokens. File downloads use the
authenticated file route or a single-use token link.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.invoices import Application, Instructor
from app.models.research import User
from app.schemas.invoices import ActionInfoOut, ActionResponse, ApplicationOut, RejectRequest
from app.services import approval_service, invoice_service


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
    route: Optional[str] = Form(default=None),
    is_urgent: bool = Form(default=False),
    urgency_reason: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    """Upload a .docx or .pdf application and email the HOD or instructor."""
    content = await file.read(invoice_service.MAX_FILE_BYTES + 1)
    return invoice_service.submit_application(
        db=db,
        current_user=current_user,
        filename=file.filename,
        content=content,
        teacher_name=teacher_name,
        note=note,
        route=route,
        is_urgent=is_urgent,
        urgency_reason=urgency_reason,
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


@router.get("/applications/{application_id}/file")
def download_application_file(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the uploaded file. Only the student owner and assigned approvers can use it."""
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    allowed = application.student_id == current_user.id
    if not allowed:
        instructor = (
            db.query(Instructor).filter(Instructor.user_id == current_user.id).first()
        )
        if instructor is not None and instructor.id in (
            application.recipient_id,
            application.teacher_id,
        ):
            allowed = True
    if not allowed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    path = invoice_service.resolve_file_path(application)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The uploaded file was not found.",
        )
    return FileResponse(path, filename=application.file_name)


@router.get("/download/{token}")
def download_application_by_token(
    token: str,
    db: Session = Depends(get_db),
):
    """Download a large file with a single-use link from an email. No login is needed."""
    application, file_path, message = invoice_service.resolve_download_token(db, token)
    if application is None or file_path is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)
    return FileResponse(file_path, filename=application.file_name)


@router.get("/action/{token}", response_model=ActionInfoOut)
def get_action_info(
    token: str,
    db: Session = Depends(get_db),
) -> ActionInfoOut:
    """Show the request behind an approval link. No login is needed."""
    return approval_service.get_action_info(db, token)


@router.post("/action/{token}/approve", response_model=ActionResponse)
def approve_application(
    token: str,
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Approve the request for this step. HOD approval sends a new link to the instructor."""
    return approval_service.approve_application_token(db, token)


@router.post("/action/{token}/reject", response_model=ActionResponse)
def reject_application(
    token: str,
    payload: RejectRequest,
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Reject the request and save the required rejection note."""
    return approval_service.reject_application_token(db, token, payload.note)
