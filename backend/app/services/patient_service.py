"""Patient CRUD service backed by Supabase PostgreSQL."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from ..core.security import AuthenticatedUser
from ..models.domain import UserRole
from ..schemas.patient import PatientCreateRequest, PatientUpdateRequest
from .supabase_client import SupabaseClient


class PatientService:
    def __init__(self, supabase: SupabaseClient) -> None:
        self.supabase = supabase

    async def list_patients(
        self,
        user: AuthenticatedUser,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        offset = (page - 1) * page_size
        params: dict[str, str] = {
            "select": "*",
            "order": "created_at.desc",
            "limit": str(page_size),
            "offset": str(offset),
        }
        # Doctors see only their assigned patients; admins see all.
        if user.role != UserRole.ADMIN:
            params["assigned_doctor_id"] = f"eq.{user.user_id}"

        if search and search.strip():
            term = search.strip().replace(",", "")
            params["or"] = f"(full_name.ilike.*{term}*,medical_record_number.ilike.*{term}*)"

        return await self.supabase.select_with_count("patients", params=params)

    async def get_patient(self, patient_id: str, user: AuthenticatedUser) -> dict[str, Any]:
        params: dict[str, str] = {"id": f"eq.{patient_id}", "select": "*", "limit": "1"}
        rows = await self.supabase.select("patients", params=params)
        if not rows:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
        patient = rows[0]
        if user.role != UserRole.ADMIN and patient.get("assigned_doctor_id") != user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view this patient record.",
            )
        return patient

    async def create_patient(
        self,
        payload: PatientCreateRequest,
        user: AuthenticatedUser,
    ) -> dict[str, Any]:
        record = payload.model_dump(mode="json", exclude_none=True)
        record["assigned_doctor_id"] = user.user_id
        record["created_by"] = user.user_id
        return await self.supabase.insert("patients", record)

    async def update_patient(
        self,
        patient_id: str,
        payload: PatientUpdateRequest,
        user: AuthenticatedUser,
    ) -> dict[str, Any]:
        await self.get_patient(patient_id, user)
        updates = payload.model_dump(mode="json", exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update.",
            )
        rows = await self.supabase.update("patients", {"id": f"eq.{patient_id}"}, updates)
        return rows[0] if rows else {}

    async def delete_patient(self, patient_id: str, user: AuthenticatedUser) -> None:
        await self.get_patient(patient_id, user)
        await self.supabase.delete("patients", {"id": f"eq.{patient_id}"})
