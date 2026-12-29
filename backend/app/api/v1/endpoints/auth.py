"""Authentication profile & Administrator management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ....core.security import AuthenticatedUser, get_current_user, require_admin
from ....schemas.auth import (
    AdminRoleUpdateRequest,
    AdminStatsResponse,
    ProfileResponse,
    ProfileUpdateRequest,
)
from ....schemas.common import PaginatedResponse
from ....services.admin_service import AdminService
from ....services.supabase_client import SupabaseClient, get_supabase_client
from ....utils.responses import paginate

router = APIRouter(prefix="/auth", tags=["Auth & Admin"])


def _get_admin_service(supabase: SupabaseClient = Depends(get_supabase_client)) -> AdminService:
    return AdminService(supabase)


@router.get("/me", response_model=ProfileResponse, summary="Get authenticated user profile")
async def get_me(user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    return user.profile


@router.patch("/me", response_model=ProfileResponse, summary="Update own clinician profile")
async def update_me(
    payload: ProfileUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile fields provided for update.",
        )
    rows = await supabase.update("profiles", {"id": f"eq.{user.user_id}"}, updates)
    return rows[0] if rows else user.profile


@router.get(
    "/admin/users",
    response_model=PaginatedResponse[ProfileResponse],
    summary="List all user accounts (Admin only)",
)
async def admin_list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    _admin: AuthenticatedUser = Depends(require_admin),
    service: AdminService = Depends(_get_admin_service),
) -> dict:
    items, total = await service.list_profiles(page=page, page_size=page_size)
    return paginate(items, total, page, page_size)


@router.patch(
    "/admin/users/{user_id}/role",
    response_model=ProfileResponse,
    summary="Update a user's role or active status (Admin only)",
)
async def admin_update_user_role(
    user_id: str,
    payload: AdminRoleUpdateRequest,
    admin: AuthenticatedUser = Depends(require_admin),
    service: AdminService = Depends(_get_admin_service),
) -> dict:
    if user_id == admin.user_id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own active account.",
        )
    updated = await service.update_user_role(user_id, payload)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found.")
    return updated


@router.get(
    "/admin/stats",
    response_model=AdminStatsResponse,
    summary="Application statistics (Admin only)",
)
async def admin_stats(
    _admin: AuthenticatedUser = Depends(require_admin),
    service: AdminService = Depends(_get_admin_service),
) -> dict:
    return await service.get_application_stats()


@router.get(
    "/admin/activity",
    summary="Recent screening activity stream (Admin only)",
)
async def admin_activity(
    limit: int = Query(default=30, ge=1, le=100),
    _admin: AuthenticatedUser = Depends(require_admin),
    service: AdminService = Depends(_get_admin_service),
) -> dict:
    return {"items": await service.list_recent_activity(limit=limit)}
