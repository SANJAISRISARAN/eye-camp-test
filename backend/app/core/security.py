"""Supabase JWT verification and role-based access control dependencies."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from .config import Settings, get_settings
from ..models.domain import UserRole
from ..services.supabase_client import SupabaseClient, SupabaseNotConfiguredError, get_supabase_client

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified user identity and authoritative application role from `profiles`."""

    user_id: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    access_token: str
    profile: dict[str, Any]


def _verify_jwt_locally(token: str, settings: Settings) -> dict[str, Any]:
    """Verify Supabase JWT using HS256 secret or project JWKS endpoint."""
    # Strategy 1: HS256 shared JWT secret (classic Supabase configuration)
    if settings.supabase_jwt_secret:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
            options={"verify_exp": True, "verify_aud": True},
        )

    # Strategy 2: Asymmetric JWKS verification (newer Supabase ECC/RS256 signing keys)
    if settings.supabase_url:
        jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
        jwk_client = PyJWKClient(jwks_url, timeout=5)
        signing_key = jwk_client.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256", "ES256"],
            audience="authenticated",
            options={"verify_exp": True, "verify_aud": True},
        )

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Supabase JWT verification is not configured on the backend.",
    )


async def _verify_token_with_supabase_auth(token: str, settings: Settings) -> dict[str, Any]:
    """Fallback online verification against Supabase Auth `/auth/v1/user`."""
    api_key = settings.supabase_anon_key or settings.supabase_service_role_key
    if not settings.supabase_url or not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is not configured on the backend.",
        )

    url = f"{settings.supabase_url.rstrip('/')}/auth/v1/user"
    headers = {"Authorization": f"Bearer {token}", "apikey": api_key}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(url, headers=headers)
    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )
    data = resp.json()
    return {"sub": data.get("id"), "email": data.get("email", "")}


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> AuthenticatedUser:
    """Authenticate Bearer JWT and load authoritative role from Supabase `profiles`."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not settings.is_supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Supabase is not configured. Set SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, "
                "and SUPABASE_JWT_SECRET in backend/.env."
            ),
        )

    token = credentials.credentials
    try:
        claims = _verify_jwt_locally(token, settings)
    except HTTPException:
        raise
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        ) from exc
    except Exception as local_exc:
        logger.debug("Local JWT verification failed (%s); falling back to Auth API.", local_exc)
        claims = await _verify_token_with_supabase_auth(token, settings)

    user_id = str(claims.get("sub") or "")
    email = str(claims.get("email") or "")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing subject claim.",
        )

    try:
        rows = await supabase.select(
            "profiles",
            params={"id": f"eq.{user_id}", "select": "*", "limit": "1"},
        )
    except SupabaseNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User profile not found. Contact an administrator to provision your account.",
        )

    profile = rows[0]
    if not profile.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact an administrator.",
        )

    try:
        role = UserRole(profile.get("role", UserRole.DOCTOR.value))
    except ValueError:
        role = UserRole.DOCTOR

    return AuthenticatedUser(
        user_id=user_id,
        email=str(profile.get("email") or email),
        full_name=str(profile.get("full_name") or ""),
        role=role,
        is_active=bool(profile.get("is_active", True)),
        access_token=token,
        profile=profile,
    )


async def require_doctor_or_admin(
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    """Allow access to authenticated doctors and administrators."""
    if user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this clinical resource.",
        )
    return user


async def require_admin(
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    """Restrict access strictly to administrators."""
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role is required to perform this action.",
        )
    return user
