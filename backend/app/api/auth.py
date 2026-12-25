"""Authentication routes supporting local accounts and Supabase JWT session syncing."""

import uuid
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
from app.models.research import User
from app.schemas.approvals import FacultyEmailUpdate, FacultyOut
from app.schemas.research import (
    AuthConfigOut,
    AuthResponse,
    RoleUpdateRequest,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)


router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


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
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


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
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated researcher profile."""
    return UserOut.model_validate(current_user)


@router.get("/users", response_model=list[UserOut])
def list_users(
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    """List accounts for administrator role management."""
    return [UserOut.model_validate(user) for user in db.query(User).order_by(User.created_at.desc()).all()]


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    _: User = Depends(require_roles("administrator")),
    db: Session = Depends(get_db),
) -> UserOut:
    """Assign one of the approved platform roles."""
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    user.role = payload.role
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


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
