"""Administrator analytics, user management, and screening activity service."""

from __future__ import annotations

from typing import Any

from ..schemas.auth import AdminRoleUpdateRequest
from .supabase_client import SupabaseClient


class AdminService:
    def __init__(self, supabase: SupabaseClient) -> None:
        self.supabase = supabase

    async def list_profiles(
        self, page: int = 1, page_size: int = 50
    ) -> tuple[list[dict[str, Any]], int]:
        offset = (page - 1) * page_size
        return await self.supabase.select_with_count(
            "profiles",
            params={
                "select": "*",
                "order": "created_at.desc",
                "limit": str(page_size),
                "offset": str(offset),
            },
        )

    async def update_user_role(
        self, target_user_id: str, payload: AdminRoleUpdateRequest
    ) -> dict[str, Any]:
        updates: dict[str, Any] = {"role": payload.role.value}
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active
        rows = await self.supabase.update(
            "profiles",
            {"id": f"eq.{target_user_id}"},
            updates,
        )
        return rows[0] if rows else {}

    async def get_application_stats(self) -> dict[str, Any]:
        profiles, total_users = await self.supabase.select_with_count(
            "profiles", params={"select": "role"}
        )
        _, total_patients = await self.supabase.select_with_count(
            "patients", params={"select": "id", "limit": "1"}
        )
        _, total_images = await self.supabase.select_with_count(
            "retinal_images", params={"select": "id", "limit": "1"}
        )
        predictions, total_predictions = await self.supabase.select_with_count(
            "predictions", params={"select": "predicted_class,referable_dr"}
        )
        _, total_reviews = await self.supabase.select_with_count(
            "clinical_reviews", params={"select": "id", "limit": "1"}
        )
        _, total_reports = await self.supabase.select_with_count(
            "screening_reports", params={"select": "id", "limit": "1"}
        )

        grade_dist = {str(i): 0 for i in range(5)}
        referable_count = 0
        for p in predictions:
            key = str(p.get("predicted_class", 0))
            if key in grade_dist:
                grade_dist[key] += 1
            if p.get("referable_dr") or int(p.get("predicted_class", 0)) >= 2:
                referable_count += 1

        return {
            "total_users": total_users,
            "total_doctors": sum(1 for u in profiles if u.get("role") == "doctor"),
            "total_admins": sum(1 for u in profiles if u.get("role") == "admin"),
            "total_patients": total_patients,
            "total_images": total_images,
            "total_predictions": total_predictions,
            "total_reviews": total_reviews,
            "total_reports": total_reports,
            "grade_distribution": grade_dist,
            "referable_count": referable_count,
        }

    async def list_recent_activity(self, limit: int = 30) -> list[dict[str, Any]]:
        return await self.supabase.select(
            "predictions",
            params={
                "select": "id,predicted_class,predicted_label,confidence,model_version,referable_dr,created_at,patients(medical_record_number,full_name)",
                "order": "created_at.desc",
                "limit": str(limit),
            },
        )
