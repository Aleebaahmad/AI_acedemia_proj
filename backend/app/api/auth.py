"""Authentication routes supporting local accounts and Supabase JWT session syncing."""

import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.database.session import get_db
from app.models.invoices import Instructor
from app.models.research import FacultyAccessRequest, Notification, User
from app.schemas.approvals import FacultyEmailUpdate, FacultyOut
from app.schemas.research import (
    AuthConfigOut,
    AuthResponse,
    FacultyAccessDecisionRequest,
    FacultyAccessRequestCreate,
    FacultyAccessRequestOut,
    ProfileUpdateRequest,
    RoleUpdateRequest,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)


router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserOut:
    try:
        sec = json.loads(user.secondary_roles or "[]") if isinstance(user.secondary_roles, str) else []
        if not isinstance(sec, list):
            sec = []
    except (ValueError, TypeError):
        sec = []
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        institution=user.institution,
        department=user.department,
        bio=user.bio,
        research_interests=user.research_interests,
        role=user.role,
        secondary_roles=sec,
        is_verified=bool(user.is_verified),
        auth_provider=user.auth_provider,
        created_at=user.created_at,
    )


@router.get("/config", response_model=AuthConfigOut)
def get_auth_config() -> AuthConfigOut:
    """Expose non-secret authentication capabilities to the frontend."""
    return AuthConfigOut(
        local_auth_enabled=True,
        supabase_enabled=settings.supabase_configured,
        database_backend=settings.database_backend,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Register a new local researcher account."""
    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email or "." not in normalized_email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid email address.")

    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        id=str(uuid.uuid4()),
        email=normalized_email,
        full_name=payload.full_name.strip(),
        institution=payload.institution.strip() if payload.institution else None,
        role="student",
        password_hash=hash_password(payload.password),
        auth_provider="local",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.post("/login", response_model=AuthResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Authenticate an existing researcher with email and password."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated researcher profile."""
    return _serialize_user(current_user)


@router.patch("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update the authenticated user's own non-privileged profile fields."""
    updates = payload.model_dump(exclude_unset=True)
    for field in ("full_name", "institution", "department", "bio", "research_interests"):
        if field in updates:
            val = updates[field]
            setattr(current_user, field, val.strip() if isinstance(val, str) else val)
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.post("/faculty-request", response_model=FacultyAccessRequestOut, status_code=status.HTTP_201_CREATED)
def submit_faculty_access_request(
    payload: FacultyAccessRequestCreate,
    db: Session = Depends(get_db),
) -> FacultyAccessRequestOut:
    """Submit a faculty access request for administrator verification.

    Never creates an active elevated user automatically.
    """
    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email or "." not in normalized_email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid email address.")
    if db.query(User).filter(User.email == normalized_email).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Sign in or contact an administrator.",
        )
    existing_pending = (
        db.query(FacultyAccessRequest)
        .filter(FacultyAccessRequest.email == normalized_email, FacultyAccessRequest.status == "pending")
        .first()
    )
    if existing_pending is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A pending faculty access request for this email already exists.",
        )

    req = FacultyAccessRequest(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        institution=payload.institution.strip() if payload.institution else None,
        department=payload.department.strip() if payload.department else None,
        designation=payload.designation.strip() if payload.designation else None,
        requested_role=payload.requested_role,
        justification=payload.justification.strip() if payload.justification else None,
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return FacultyAccessRequestOut.model_validate(req)


@router.get("/faculty-requests", response_model=list[FacultyAccessRequestOut])
def list_faculty_access_requests(
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> list[FacultyAccessRequestOut]:
    """List faculty access requests for administrator review."""
    rows = db.query(FacultyAccessRequest).order_by(FacultyAccessRequest.created_at.desc()).all()
    return [FacultyAccessRequestOut.model_validate(row) for row in rows]


@router.post("/faculty-requests/{request_id}/approve", response_model=FacultyAccessRequestOut)
def approve_faculty_access_request(
    request_id: int,
    payload: FacultyAccessDecisionRequest,
    admin_user: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> FacultyAccessRequestOut:
    """Approve a pending faculty access request and create the verified faculty account."""
    req = db.get(FacultyAccessRequest, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Faculty access request not found.")
    if req.status != "pending":
        raise HTTPException(status_code=409, detail="This request has already been processed.")
    if db.query(User).filter(User.email == req.email).first() is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    assigned_role = payload.assigned_role or req.requested_role
    new_user = User(
        id=str(uuid.uuid4()),
        email=req.email,
        full_name=req.full_name,
        institution=req.institution,
        department=req.department,
        role=assigned_role,
        is_verified=True,
        password_hash=req.password_hash,
        auth_provider="local",
    )
    db.add(new_user)
    db.flush()

    req.status = "approved"
    req.review_note = payload.note.strip() if payload.note else None
    req.reviewed_by = admin_user.id
    req.reviewed_at = datetime.now(timezone.utc)

    db.add(
        Notification(
            user_id=new_user.id,
            title="Faculty access approved",
            message=f"Your faculty account has been approved with the role '{assigned_role}'.",
            category="system",
            link="/faculty/dashboard",
        )
    )
    db.commit()
    db.refresh(req)
    return FacultyAccessRequestOut.model_validate(req)


@router.post("/faculty-requests/{request_id}/reject", response_model=FacultyAccessRequestOut)
def reject_faculty_access_request(
    request_id: int,
    payload: FacultyAccessDecisionRequest,
    admin_user: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> FacultyAccessRequestOut:
    """Reject a pending faculty access request with an optional review note."""
    req = db.get(FacultyAccessRequest, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Faculty access request not found.")
    if req.status != "pending":
        raise HTTPException(status_code=409, detail="This request has already been processed.")

    req.status = "rejected"
    req.review_note = payload.note.strip() if payload.note else None
    req.reviewed_by = admin_user.id
    req.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(req)
    return FacultyAccessRequestOut.model_validate(req)


@router.get("/users", response_model=list[UserOut])
def list_users(
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    """List accounts for administrator role management."""
    return [_serialize_user(user) for user in db.query(User).order_by(User.created_at.desc()).all()]


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> UserOut:
    """Assign one of the approved platform roles and optional secondary roles."""
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    user.role = payload.role
    if payload.secondary_roles is not None:
        allowed_secondary = {"supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator"}
        cleaned = sorted({r.strip().lower() for r in payload.secondary_roles if r.strip().lower() in allowed_secondary})
        user.secondary_roles = json.dumps(cleaned)
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


def _faculty_out(row: Instructor) -> FacultyOut:
    return FacultyOut(
        id=row.id,
        name=row.name,
        designation=row.designation,
        role=row.role,
        instructor_type=row.instructor_type,
        area_of_interest=row.area_of_interest,
        email=row.email,
    )


@router.get("/faculty", response_model=list[FacultyOut])
def list_faculty(
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> list[FacultyOut]:
    """List the faculty directory for administrator email management."""
    rows = db.query(Instructor).order_by(Instructor.name.asc()).all()
    return [_faculty_out(row) for row in rows]


@router.patch("/faculty/{faculty_id}/email", response_model=FacultyOut)
def update_faculty_email(
    faculty_id: int,
    payload: FacultyEmailUpdate,
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> FacultyOut:
    """Add or change a faculty email address. An empty value clears it."""
    row = db.get(Instructor, faculty_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Faculty member not found.")
    email = payload.email.strip().lower()
    if email and ("@" not in email or "." not in email.split("@")[-1]):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Enter a valid email address.",
        )
    if email:
        clash = (
            db.query(Instructor)
            .filter(Instructor.email == email, Instructor.id != faculty_id)
            .first()
        )
        if clash is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This email is already used by another faculty member.",
            )
    row.email = email or None
    db.commit()
    db.refresh(row)
    return _faculty_out(row)
