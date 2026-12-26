"""Authentication, password hashing, and JWT verification (Local + Supabase)."""

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Dict, Optional

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.research import User


bearer_scheme = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def hash_password(password: str) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = secrets.token_hex(16)
    iterations = 200_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    if not stored_hash or "$" not in stored_hash:
        return False
    try:
        algorithm, iter_str, salt, hex_digest = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
        ).hex()
        return hmac.compare_digest(candidate, hex_digest)
    except (ValueError, TypeError):
        return False


def create_access_token(payload: Dict[str, Any], expires_minutes: Optional[int] = None) -> str:
    """Create an HS256-signed JWT access token."""
    ttl = (expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES) * 60
    now = int(time.time())
    claims = {
        **payload,
        "iat": now,
        "exp": now + ttl,
        "iss": "academia-iq-local",
    }
    header_b64 = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(settings.APP_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_hs256_jwt(token: str, secret: str) -> Dict[str, Any]:
    """Verify an HS256 JWT signature and expiration claim."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT")
    header_b64, payload_b64, sig_b64 = parts
    header = json.loads(_b64url_decode(header_b64))
    if header.get("alg") != "HS256":
        raise ValueError("Unsupported JWT algorithm")
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid token signature")
    claims = json.loads(_b64url_decode(payload_b64))
    exp = claims.get("exp")
    if exp is not None and int(exp) < int(time.time()):
        raise ValueError("Token has expired")
    return claims


def _verify_via_supabase_api(token: str) -> Optional[Dict[str, Any]]:
    """Verify an access token directly against Supabase Auth /auth/v1/user when configured."""
    if not settings.supabase_configured:
        return None
    url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user"
    headers = {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {token}",
    }
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, headers=headers)
        if resp.status_code == 200:
            data = resp.json()
            return {
                "sub": data.get("id"),
                "email": data.get("email"),
                "user_metadata": data.get("user_metadata") or {},
                "provider": "supabase",
            }
    except httpx.HTTPError:
        return None
    return None


def verify_token_claims(token: str) -> Dict[str, Any]:
    """Validate token using local secret, Supabase JWT secret, or Supabase Auth API."""
    secrets_to_try = [(settings.APP_SECRET_KEY, "local")]
    if settings.SUPABASE_JWT_SECRET.strip():
        secrets_to_try.append((settings.SUPABASE_JWT_SECRET.strip(), "supabase"))

    for secret, provider in secrets_to_try:
        try:
            claims = decode_hs256_jwt(token, secret)
            claims.setdefault("provider", provider)
            return claims
        except ValueError:
            continue

    supabase_user = _verify_via_supabase_api(token)
    if supabase_user and supabase_user.get("sub"):
        return supabase_user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated researcher from Bearer JWT and sync local user record."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = verify_token_claims(credentials.credentials)
    user_id = claims.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        email = claims.get("email")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated account not found.",
            )
        metadata = claims.get("user_metadata") or {}
        full_name = metadata.get("full_name") or email.split("@")[0]
        existing_by_email = db.query(User).filter(User.email == email).first()
        if existing_by_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This verified external identity requires explicit account linking.",
            )
        user = User(
            id=user_id,
            email=email,
            full_name=full_name,
            institution=metadata.get("institution"),
            role="student",
            auth_provider=claims.get("provider", "supabase"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    return user


ROLE_ALIASES = {
    "admin": "administrator",
    "fyp_coordinator": "coordinator",
    "researcher": "student",
    "teacher": "supervisor",
    "instructor": "supervisor",
}

FACULTY_ROLES = {"supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator"}


def normalize_role(role: Optional[str]) -> str:
    raw = (role or "student").strip().lower()
    return ROLE_ALIASES.get(raw, raw)


def get_effective_roles(user: User) -> set[str]:
    """Return normalized primary + secondary roles held by a user."""
    roles = {normalize_role(user.role)}
    raw_role = (user.role or "").strip().lower()
    if raw_role:
        roles.add(raw_role)
    raw_secondary = getattr(user, "secondary_roles", None) or "[]"
    try:
        parsed = json.loads(raw_secondary) if isinstance(raw_secondary, str) else list(raw_secondary)
        if isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, str) and item.strip():
                    roles.add(item.strip().lower())
                    roles.add(normalize_role(item))
    except (ValueError, TypeError):
        pass
    return roles


def is_faculty_user(user: User) -> bool:
    return bool(get_effective_roles(user) & FACULTY_ROLES)


def require_roles(*allowed_roles: str):
    """FastAPI dependency that rejects users without an approved role."""
    normalized = {role.strip().lower() for role in allowed_roles}
    normalized |= {normalize_role(role) for role in allowed_roles}

    def role_guard(current_user: User = Depends(get_current_user)) -> User:
        effective = get_effective_roles(current_user)
        if not (effective & normalized):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )
        return current_user

    return role_guard
