"""Student endpoints for FYP supervisor requests only.

Research requests use their own module: /api/v1/research-requests.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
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


router = APIRouter(
    prefix="/api/v1/fyp-supervisor-requests", tags=["FYP Supervisor Requests"]
)

FYP_TYPE = approval_service.TYPE_FYP


def _int_or_none(value) -> Optional[int]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


@router.get("/options", response_model=SupervisorOptionsOut)
def get_supervisor_options(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupervisorOptionsOut:
    """List FYP faculty (supervisors and co-supervisors) for the request form."""
    return approval_service.get_supervisor_options(db)


@router.get("", response_model=List[SupervisorRequestOut])
def list_supervisor_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SupervisorRequestOut]:
    """List FYP supervisor requests submitted by the signed-in student."""
    return approval_service.list_student_supervisor_requests(db, current_user, FYP_TYPE)


@router.post("", response_model=SupervisorRequestOut, status_code=status.HTTP_201_CREATED)
async def create_supervisor_request(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupervisorRequestOut:
    """Submit one FYP request to a supervisor and a co-supervisor together.

    Accepts JSON or multipart form data. An optional uploaded file is attached
    to both approval emails.
    """
    content_type = (request.headers.get("content-type") or "").lower()
    filename: Optional[str] = None
    content: Optional[bytes] = None
    if content_type.startswith("multipart/form-data") or content_type.startswith(
        "application/x-www-form-urlencoded"
    ):
        form = await request.form()
        payload = SupervisorRequestCreate(
            request_type=str(form.get("request_type") or ""),
            route=str(form.get("route") or "instructor_only"),
            supervisor_id=_int_or_none(form.get("supervisor_id")),
            instructor_id=_int_or_none(form.get("instructor_id")),
            co_supervisor_id=_int_or_none(form.get("co_supervisor_id")),
            project_id=_int_or_none(form.get("project_id")),
            message=str(form.get("message") or ""),
        )
        upload = form.get("file")
        if upload is not None and hasattr(upload, "read"):
            content = await upload.read()
            filename = getattr(upload, "filename", None)
    else:
        data = await request.json()
        payload = SupervisorRequestCreate(**data)

    supervisor_id = payload.supervisor_id or payload.instructor_id
    return approval_service.submit_supervisor_request(
        db=db,
        current_user=current_user,
        request_type=FYP_TYPE,
        route=payload.route,
        instructor_id=supervisor_id,
        co_supervisor_id=payload.co_supervisor_id,
        hod_id=payload.hod_id,
        message=payload.message,
        filename=filename,
        content=content,
        project_id=payload.project_id,
    )


@router.get("/{request_id}/file")
def download_request_file_for_approver(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the uploaded FYP request file as the assigned approver."""
    instructor, _role = approval_service.invoice_service.ensure_approver(
        db, current_user
    )
    request = db.get(approval_service.SupervisorRequest, request_id)
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Request not found."
        )
    if instructor.id not in (
        request.instructor_id,
        request.co_supervisor_id,
        request.hod_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This request is not addressed to you.",
        )
    path = approval_service._request_file_path(request)
    if path is None or not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="File not found."
        )
    return FileResponse(path, filename=request.file_name or path.name)


@router.get("/download/{token}")
def download_request_file(token: str, db: Session = Depends(get_db)):
    """Download an uploaded FYP request file with a single-use email link."""
    request, path, message = approval_service.resolve_request_download_token(db, token)
    if request is None or path is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)
    return FileResponse(path, filename=request.file_name or path.name)
