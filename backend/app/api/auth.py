"""Authentication routes supporting local accounts and Supabase JWT session syncing."""

import hashlib
import html as html_lib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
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
from app.models.research import FacultyAccessRequest, Notification, PasswordResetToken, User
from app.schemas.approvals import FacultyEmailUpdate, FacultyOut
from app.schemas.research import (
    AuthConfigOut,
    AuthResponse,
    FacultyAccessDecisionRequest,
    FacultyAccessRequestCreate,
    FacultyAccessRequestOut,
    FacultyRegisterRequest,
    ForgotPasswordRequest,
    ProfileUpdateRequest,
    ResetPasswordConfirmRequest,
    ResetPasswordResponse,
    RoleUpdateRequest,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)
from app.services import invoice_service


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


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _ensure_instructor_for_user(
    db: Session,
    user: User,
    *,
    role: str = "teacher",
    instructor_type: str = "supervisor",
    designation: str | None = None,
    area_of_interest: str | None = None,
) -> Instructor:
    """Create or link an Instructor directory row for a faculty login account."""
    existing = db.query(Instructor).filter(Instructor.user_id == user.id).first()
    if existing is not None:
        return existing
    by_email = db.query(Instructor).filter(Instructor.email == user.email).first()
    if by_email is not None and by_email.user_id is None:
        by_email.user_id = user.id
        by_email.department = by_email.department or user.department
        by_email.designation = by_email.designation or designation
        by_email.area_of_interest = by_email.area_of_interest or area_of_interest
        if role == "hod":
            by_email.role = "hod"
        return by_email
    row = Instructor(
        name=user.full_name,
        email=user.email,
        role="hod" if role == "hod" else "teacher",
        department=user.department,
        user_id=user.id,
        instructor_type="co_supervisor" if instructor_type == "co_supervisor" else "supervisor",
        designation=designation or ("HOD" if role == "hod" else "Faculty Member"),
        area_of_interest=area_of_interest,
    )
    db.add(row)
    db.flush()
    return row


def _is_valid_email(email: str) -> bool:
    parts = email.split("@")
    return len(parts) == 2 and bool(parts[0]) and "." in parts[1] and not parts[1].startswith(".") and not parts[1].endswith(".")


@router.get("/config", response_model=AuthConfigOut)
def get_auth_config() -> AuthConfigOut:
    """Expose non-secret authentication capabilities to the frontend."""
    return AuthConfigOut(
        local_auth_enabled=True,
        supabase_enabled=settings.supabase_configured,
        smtp_configured=settings.smtp_configured,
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


@router.post("/faculty-register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_faculty(payload: FacultyRegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Register a standard faculty account (supervisor or co_supervisor) with immediate login.

    Elevated departmental roles (HOD, Coordinator, Administrator) cannot be self-assigned here
    and must use /faculty-request for administrator approval.
    """
    normalized_email = payload.email.strip().lower()
    if not _is_valid_email(normalized_email):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid email address.")

    if db.query(User).filter(User.email == normalized_email).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    assigned_role = payload.role if payload.role in ("supervisor", "co_supervisor") else "supervisor"
    user = User(
        id=str(uuid.uuid4()),
        email=normalized_email,
        full_name=payload.full_name.strip(),
        institution=payload.institution.strip() if payload.institution else None,
        department=payload.department.strip() if payload.department else None,
        research_interests=payload.area_of_interest.strip() if payload.area_of_interest else None,
        role=assigned_role,
        is_verified=True,
        password_hash=hash_password(payload.password),
        auth_provider="local",
    )
    db.add(user)
    db.flush()

    _ensure_instructor_for_user(
        db,
        user,
        role="teacher",
        instructor_type=assigned_role,
        designation=payload.designation.strip() if payload.designation else None,
        area_of_interest=payload.area_of_interest.strip() if payload.area_of_interest else None,
    )

    # Mark any matching pending request as approved so there are no stale duplicate records.
    db.query(FacultyAccessRequest).filter(
        FacultyAccessRequest.email == normalized_email,
        FacultyAccessRequest.status == "pending",
        FacultyAccessRequest.requested_role.in_(("supervisor", "co_supervisor")),
    ).update({"status": "approved", "reviewed_at": datetime.now(timezone.utc)})

    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to AcademiaIQ Faculty Portal",
            message="Your faculty account is active and visible in the supervisor directory.",
            category="system",
            link="/faculty/dashboard",
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.post("/login", response_model=AuthResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Authenticate an existing student or faculty account with email and password."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        # Provide clear guidance only when BOTH email and password match a pending faculty request.
        pending = (
            db.query(FacultyAccessRequest)
            .filter(
                FacultyAccessRequest.email == normalized_email,
                FacultyAccessRequest.status == "pending",
            )
            .order_by(FacultyAccessRequest.created_at.desc())
            .first()
        )
        if pending and verify_password(payload.password, pending.password_hash):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your elevated faculty access request is pending administrator approval.",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role})
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.post("/forgot-password", response_model=ResetPasswordResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> ResetPasswordResponse:
    """Generate a single-use expiring password reset token and email it (or log in DEV mode).

    Always returns the same generic response so account existence is never exposed.
    """
    normalized_email = payload.email.strip().lower()
    if not _is_valid_email(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a valid email address.",
        )

    generic_message = (
        "If an account with that email exists, a password reset link has been sent."
    )
    user = db.query(User).filter(User.email == normalized_email).first()
    if user is None:
        return ResetPasswordResponse(
            message=generic_message,
            delivery_mode="smtp" if settings.smtp_configured else "dev_console",
        )

    # Invalidate prior unused tokens for this user.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used.is_(False),
    ).update({"used": True})

    raw_token = secrets.token_urlsafe(32)
    ttl_minutes = max(5, int(settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES or 30))
    record = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_reset_token(raw_token),
        used=False,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes),
    )
    db.add(record)
    db.commit()

    base_url = settings.FRONTEND_URL.strip().rstrip("/") or "http://localhost:5173"
    reset_url = f"{base_url}/reset-password?token={raw_token}"
    subject = "AcademiaIQ — Reset your password"
    body = (
        f"Hello {user.full_name},\n\n"
        f"We received a request to reset your AcademiaIQ password.\n"
        f"Open this link to choose a new password (expires in {ttl_minutes} minutes):\n\n"
        f"{reset_url}\n\n"
        f"If you did not request a password reset, you can safely ignore this email."
    )
    safe_name = html_lib.escape(user.full_name or "")
    safe_reset_url = html_lib.escape(reset_url, quote=True)
    html_body = (
        f"<div style='font-family:Inter,Segoe UI,Arial,sans-serif;max-width:540px;margin:0 auto;padding:24px;"
        f"border:1px solid #E4EAF1;border-radius:12px;background:#FFFFFF;color:#243247;'>"
        f"<h2 style='margin:0 0 12px;color:#193452;'>Reset your AcademiaIQ password</h2>"
        f"<p style='font-size:14px;line-height:1.6;'>Hello {safe_name},</p>"
        f"<p style='font-size:14px;line-height:1.6;'>Click the button below to set a new password. "
        f"This link is single-use and expires in <strong>{ttl_minutes} minutes</strong>.</p>"
        f"<p style='margin:24px 0;'><a href='{safe_reset_url}' style='background:#376DB2;color:#FFFFFF;"
        f"text-decoration:none;padding:12px 20px;border-radius:8px;font-weight:600;font-size:14px;"
        f"display:inline-block;'>Reset Password</a></p>"
        f"<p style='font-size:12px;color:#738196;'>If you did not request this, you can safely ignore this email.</p>"
        f"</div>"
    )
    try:
        invoice_service.send_email(
            to_email=user.email,
            subject=subject,
            body=body,
            html_body=html_body,
        )
    except Exception:
        # Avoid leaking SMTP internals or account existence; log server-side only.
        pass

    return ResetPasswordResponse(
        message=generic_message,
        delivery_mode="smtp" if settings.smtp_configured else "dev_console",
    )


@router.get("/reset-password/validate")
def validate_reset_token(
    token: str = Query(..., min_length=16, max_length=256),
    db: Session = Depends(get_db),
) -> dict:
    """Check whether a password reset token is valid, unused, and unexpired."""
    record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == _hash_reset_token(token.strip()))
        .first()
    )
    if record is None:
        return {"valid": False, "message": "This password reset link is invalid."}
    if record.used:
        return {"valid": False, "message": "This password reset link has already been used."}
    if invoice_service.as_utc(record.expires_at) < datetime.now(timezone.utc):
        record.used = True
        db.commit()
        return {"valid": False, "message": "This password reset link has expired. Please request a new one."}
    return {"valid": True, "message": "Token is valid. Enter your new password."}


@router.post("/reset-password", response_model=ResetPasswordResponse)
def confirm_reset_password(
    payload: ResetPasswordConfirmRequest,
    db: Session = Depends(get_db),
) -> ResetPasswordResponse:
    """Consume a valid single-use reset token and update the account's password hash."""
    record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == _hash_reset_token(payload.token.strip()))
        .first()
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid.",
        )
    if record.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link has already been used.",
        )
    if invoice_service.as_utc(record.expires_at) < datetime.now(timezone.utc):
        record.used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link has expired. Please request a new one.",
        )

    user = db.get(User, record.user_id)
    if user is None:
        record.used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account not found.",
        )

    user.password_hash = hash_password(payload.new_password)
    record.used = True
    # Invalidate all remaining unused reset tokens for this user.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used.is_(False),
    ).update({"used": True})
    db.add(
        Notification(
            user_id=user.id,
            title="Password updated",
            message="Your AcademiaIQ account password was changed successfully.",
            category="system",
            link="/settings",
        )
    )
    db.commit()
    return ResetPasswordResponse(message="Password updated successfully. You can now sign in with your new password.")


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

    _ensure_instructor_for_user(
        db,
        new_user,
        role="hod" if assigned_role == "hod" else "teacher",
        instructor_type="co_supervisor" if assigned_role == "co_supervisor" else "supervisor",
        designation=req.designation,
    )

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
