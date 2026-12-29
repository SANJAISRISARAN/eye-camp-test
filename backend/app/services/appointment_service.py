"""Follow-up appointment management service with explicit RBAC enforcement.

Because the backend communicates with Supabase using the service-role key
(which bypasses RLS), every operation in this service explicitly validates:
- active user role (`doctor` vs `admin`),
- patient assignment/ownership,
- doctor ownership of appointments, and
- prediction-to-patient integrity.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status

from ..core.security import AuthenticatedUser
from ..models.domain import AppointmentStatus, UserRole
from ..schemas.appointment import AppointmentCreateRequest, AppointmentUpdateRequest
from .patient_service import PatientService
from .supabase_client import SupabaseClient

APPOINTMENT_SELECT = (
    "*,patients(id,full_name,medical_record_number,assigned_doctor_id,phone,email),"
    "profiles!appointments_doctor_id_fkey(id,full_name,email,specialization),"
    "predictions(id,predicted_class,predicted_label,confidence,created_at)"
)


class AppointmentService:
    def __init__(self, supabase: SupabaseClient, patient_service: PatientService) -> None:
        self.supabase = supabase
        self.patient_service = patient_service

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_iso_dt(value: Any) -> datetime | None:
        if not value:
            return None
        if isinstance(value, datetime):
            dt = value
        else:
            raw = str(value).strip()
            if raw.endswith("Z"):
                raw = raw[:-1] + "+00:00"
            try:
                dt = datetime.fromisoformat(raw)
            except ValueError:
                return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    @classmethod
    def _decorate_row(
        cls,
        row: dict[str, Any],
        now_utc: datetime | None = None,
        tz_offset_minutes: int = 0,
    ) -> dict[str, Any]:
        now = now_utc or datetime.now(timezone.utc)
        local_tz = timezone(timedelta(minutes=tz_offset_minutes))
        appt_dt = cls._parse_iso_dt(row.get("appointment_date"))
        status_val = str(row.get("status") or AppointmentStatus.SCHEDULED.value)

        is_today = False
        is_overdue = False
        if appt_dt is not None:
            is_today = appt_dt.astimezone(local_tz).date() == now.astimezone(local_tz).date()
            is_overdue = (
                status_val == AppointmentStatus.SCHEDULED.value
                and appt_dt < now
            )

        patient_obj = row.get("patients") if isinstance(row.get("patients"), dict) else row.get("patient")
        doctor_obj = row.get("profiles") if isinstance(row.get("profiles"), dict) else row.get("doctor")
        prediction_obj = row.get("predictions") if isinstance(row.get("predictions"), dict) else row.get("prediction")

        return {
            "id": str(row["id"]),
            "patient_id": str(row["patient_id"]),
            "doctor_id": str(row["doctor_id"]),
            "prediction_id": str(row["prediction_id"]) if row.get("prediction_id") else None,
            "appointment_date": row["appointment_date"],
            "reason": row["reason"],
            "notes": row.get("notes"),
            "status": status_val,
            "is_overdue": is_overdue,
            "is_today": is_today,
            "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"),
            "patient": patient_obj,
            "doctor": doctor_obj,
            "prediction": prediction_obj,
        }

    async def _validate_prediction_belongs_to_patient(
        self, prediction_id: str, patient_id: str
    ) -> None:
        rows = await self.supabase.select(
            "predictions",
            params={"id": f"eq.{prediction_id}", "select": "id,patient_id", "limit": "1"},
        )
        if not rows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated screening prediction was not found.",
            )
        if str(rows[0].get("patient_id")) != str(patient_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Associated screening prediction does not belong to the selected patient.",
            )

    @staticmethod
    def _ensure_not_in_past(dt: datetime, field_name: str = "appointment_date") -> None:
        now = datetime.now(timezone.utc)
        # Allow a tiny 60s grace window for network/form submit latency
        if dt < now - timedelta(seconds=60):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{field_name} cannot be scheduled in the past.",
            )

    async def _fetch_raw_appointment(self, appointment_id: str) -> dict[str, Any]:
        rows = await self.supabase.select(
            "appointments",
            params={"id": f"eq.{appointment_id}", "select": APPOINTMENT_SELECT, "limit": "1"},
        )
        if not rows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found.",
            )
        return rows[0]

    @staticmethod
    def _assert_appointment_access(row: dict[str, Any], user: AuthenticatedUser) -> None:
        if user.role == UserRole.ADMIN:
            return
        patient = row.get("patients") if isinstance(row.get("patients"), dict) else {}
        assigned_doctor = patient.get("assigned_doctor_id")
        if str(row.get("doctor_id")) != user.user_id or (
            assigned_doctor is not None and str(assigned_doctor) != user.user_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this appointment.",
            )

    # ------------------------------------------------------------------
    # Public service methods
    # ------------------------------------------------------------------

    async def create_appointment(
        self,
        payload: AppointmentCreateRequest,
        user: AuthenticatedUser,
    ) -> dict[str, Any]:
        # Strictly allow only active doctors to create appointments
        if user.role != UserRole.DOCTOR or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only active doctors can schedule follow-up appointments.",
            )

        self._ensure_not_in_past(payload.appointment_date)

        # Verifies patient exists AND belongs to this doctor
        await self.patient_service.get_patient(str(payload.patient_id), user)

        if payload.prediction_id is not None:
            await self._validate_prediction_belongs_to_patient(
                str(payload.prediction_id), str(payload.patient_id)
            )

        record: dict[str, Any] = {
            "patient_id": str(payload.patient_id),
            "doctor_id": user.user_id,  # Never trust client-supplied doctor_id
            "prediction_id": str(payload.prediction_id) if payload.prediction_id else None,
            "appointment_date": payload.appointment_date.isoformat(),
            "reason": payload.reason,
            "notes": payload.notes,
            "status": AppointmentStatus.SCHEDULED.value,
        }
        inserted = await self.supabase.insert("appointments", record)
        full_row = await self._fetch_raw_appointment(str(inserted["id"]))
        return self._decorate_row(full_row)

    async def list_appointments(
        self,
        user: AuthenticatedUser,
        search: str | None = None,
        status_filter: AppointmentStatus | None = None,
        patient_id: UUID | None = None,
        doctor_id: UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
        tz_offset_minutes: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, str] = {
            "select": APPOINTMENT_SELECT,
            "order": "appointment_date.asc",
        }

        if user.role != UserRole.ADMIN:
            params["doctor_id"] = f"eq.{user.user_id}"
        elif doctor_id is not None:
            params["doctor_id"] = f"eq.{doctor_id}"

        if patient_id is not None:
            params["patient_id"] = f"eq.{patient_id}"
        if status_filter is not None:
            params["status"] = f"eq.{status_filter.value}"

        # Combine date_from / date_to cleanly with PostgREST `and`
        date_conditions: list[str] = []
        if date_from is not None:
            dt_from = date_from if date_from.tzinfo else date_from.replace(tzinfo=timezone.utc)
            date_conditions.append(f"appointment_date.gte.{dt_from.astimezone(timezone.utc).isoformat()}")
        if date_to is not None:
            dt_to = date_to if date_to.tzinfo else date_to.replace(tzinfo=timezone.utc)
            date_conditions.append(f"appointment_date.lte.{dt_to.astimezone(timezone.utc).isoformat()}")
        if date_conditions:
            params["and"] = f"({','.join(date_conditions)})"

        now_utc = datetime.now(timezone.utc)

        if search and search.strip():
            # Fetch matching scope and filter across patient name / MRN / reason safely
            rows = await self.supabase.select("appointments", params=params)
            needle = search.strip().lower()
            filtered = []
            for r in rows:
                if user.role != UserRole.ADMIN:
                    pt = r.get("patients") if isinstance(r.get("patients"), dict) else {}
                    if pt.get("assigned_doctor_id") and str(pt["assigned_doctor_id"]) != user.user_id:
                        continue
                pt = r.get("patients") if isinstance(r.get("patients"), dict) else {}
                haystack = " ".join(
                    [
                        str(pt.get("full_name") or ""),
                        str(pt.get("medical_record_number") or ""),
                        str(r.get("reason") or ""),
                        str(r.get("notes") or ""),
                    ]
                ).lower()
                if needle in haystack:
                    filtered.append(r)

            total = len(filtered)
            start = (page - 1) * page_size
            slice_rows = filtered[start : start + page_size]
            return [
                self._decorate_row(r, now_utc=now_utc, tz_offset_minutes=tz_offset_minutes)
                for r in slice_rows
            ], total

        offset = (page - 1) * page_size
        params["limit"] = str(page_size)
        params["offset"] = str(offset)
        rows, total = await self.supabase.select_with_count("appointments", params=params)
        if user.role != UserRole.ADMIN:
            rows = [
                r
                for r in rows
                if not (
                    isinstance(r.get("patients"), dict)
                    and r["patients"].get("assigned_doctor_id")
                    and str(r["patients"]["assigned_doctor_id"]) != user.user_id
                )
            ]
        return [
            self._decorate_row(r, now_utc=now_utc, tz_offset_minutes=tz_offset_minutes)
            for r in rows
        ], total

    async def get_appointment(
        self,
        appointment_id: UUID,
        user: AuthenticatedUser,
        tz_offset_minutes: int = 0,
    ) -> dict[str, Any]:
        row = await self._fetch_raw_appointment(str(appointment_id))
        self._assert_appointment_access(row, user)
        return self._decorate_row(row, tz_offset_minutes=tz_offset_minutes)

    async def update_appointment(
        self,
        appointment_id: UUID,
        payload: AppointmentUpdateRequest,
        user: AuthenticatedUser,
        tz_offset_minutes: int = 0,
    ) -> dict[str, Any]:
        existing = await self._fetch_raw_appointment(str(appointment_id))
        self._assert_appointment_access(existing, user)

        fields_set = payload.model_fields_set
        if not fields_set:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No appointment fields provided for update.",
            )

        updates: dict[str, Any] = {}

        if "appointment_date" in fields_set:
            if payload.appointment_date is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="appointment_date cannot be null.",
                )
            self._ensure_not_in_past(payload.appointment_date)
            updates["appointment_date"] = payload.appointment_date.isoformat()

        if "reason" in fields_set:
            if payload.reason is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="reason cannot be null.",
                )
            updates["reason"] = payload.reason

        if "notes" in fields_set:
            updates["notes"] = payload.notes

        if "status" in fields_set:
            if payload.status is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="status cannot be null.",
                )
            # If reopening a cancelled/missed appointment to scheduled without a new future date, check existing date
            if (
                payload.status == AppointmentStatus.SCHEDULED
                and existing.get("status") != AppointmentStatus.SCHEDULED.value
                and "appointment_date" not in updates
            ):
                existing_dt = self._parse_iso_dt(existing.get("appointment_date"))
                if existing_dt is not None:
                    self._ensure_not_in_past(existing_dt, field_name="appointment_date")
            updates["status"] = payload.status.value

        if "prediction_id" in fields_set:
            if payload.prediction_id is None:
                updates["prediction_id"] = None
            else:
                await self._validate_prediction_belongs_to_patient(
                    str(payload.prediction_id), str(existing["patient_id"])
                )
                updates["prediction_id"] = str(payload.prediction_id)

        await self.supabase.update(
            "appointments",
            {"id": f"eq.{appointment_id}"},
            updates,
        )
        updated_row = await self._fetch_raw_appointment(str(appointment_id))
        return self._decorate_row(updated_row, tz_offset_minutes=tz_offset_minutes)

    async def delete_appointment(
        self,
        appointment_id: UUID,
        user: AuthenticatedUser,
    ) -> None:
        existing = await self._fetch_raw_appointment(str(appointment_id))
        self._assert_appointment_access(existing, user)
        await self.supabase.delete("appointments", {"id": f"eq.{appointment_id}"})

    async def list_patient_appointments(
        self,
        patient_id: UUID,
        user: AuthenticatedUser,
        tz_offset_minutes: int = 0,
    ) -> list[dict[str, Any]]:
        # Explicitly verifies patient exists and doctor is assigned (or caller is admin)
        await self.patient_service.get_patient(str(patient_id), user)
        params: dict[str, str] = {
            "select": APPOINTMENT_SELECT,
            "patient_id": f"eq.{patient_id}",
            "order": "appointment_date.desc",
        }
        if user.role != UserRole.ADMIN:
            params["doctor_id"] = f"eq.{user.user_id}"

        rows = await self.supabase.select("appointments", params=params)
        now_utc = datetime.now(timezone.utc)
        return [
            self._decorate_row(r, now_utc=now_utc, tz_offset_minutes=tz_offset_minutes)
            for r in rows
        ]

    async def get_stats_summary(
        self,
        user: AuthenticatedUser,
        tz_offset_minutes: int = 0,
    ) -> dict[str, int]:
        params: dict[str, str] = {"select": "id,appointment_date,status"}
        if user.role != UserRole.ADMIN:
            params["doctor_id"] = f"eq.{user.user_id}"

        rows = await self.supabase.select("appointments", params=params)
        now_utc = datetime.now(timezone.utc)
        local_tz = timezone(timedelta(minutes=tz_offset_minutes))
        today_local = now_utc.astimezone(local_tz).date()

        counts = {
            "total": len(rows),
            "scheduled": 0,
            "today": 0,
            "upcoming": 0,
            "overdue": 0,
            "completed": 0,
            "cancelled": 0,
            "missed": 0,
        }

        for r in rows:
            st = str(r.get("status") or "")
            if st in counts:
                counts[st] += 1
            dt = self._parse_iso_dt(r.get("appointment_date"))
            if dt is None:
                continue
            dt_local_date = dt.astimezone(local_tz).date()
            if st == AppointmentStatus.SCHEDULED.value:
                if dt_local_date == today_local:
                    counts["today"] += 1
                if dt >= now_utc:
                    counts["upcoming"] += 1
                else:
                    counts["overdue"] += 1

        return counts
