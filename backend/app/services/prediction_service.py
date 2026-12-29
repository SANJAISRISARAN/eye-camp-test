"""Prediction history retrieval and clinician review persistence."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, status

from ..core.security import AuthenticatedUser
from ..models.domain import AppointmentStatus, ScreeningStatus, UserRole
from ..schemas.prediction import ClinicalReviewCreateRequest
from .appointment_service import AppointmentService
from .patient_service import PatientService
from .storage_service import StorageService
from .supabase_client import SupabaseClient


class PredictionService:
    def __init__(self, supabase: SupabaseClient, storage: StorageService) -> None:
        self.supabase = supabase
        self.storage = storage

    async def list_predictions(
        self,
        user: AuthenticatedUser,
        patient_id: str | None = None,
        predicted_class: int | None = None,
        min_class: int | None = None,
        review_status: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        params: dict[str, str] = {
            "select": "*,retinal_images(*),patients(id,full_name,medical_record_number,assigned_doctor_id),clinical_reviews(*)",
            "order": "created_at.desc",
        }
        if patient_id:
            params["patient_id"] = f"eq.{patient_id}"
        if predicted_class is not None:
            params["predicted_class"] = f"eq.{predicted_class}"
        elif min_class is not None:
            params["predicted_class"] = f"gte.{min_class}"
        if user.role != UserRole.ADMIN:
            params["requested_by"] = f"eq.{user.user_id}"

        date_conditions: list[str] = []
        if date_from is not None:
            dt_from = date_from if date_from.tzinfo else date_from.replace(tzinfo=timezone.utc)
            date_conditions.append(f"created_at.gte.{dt_from.astimezone(timezone.utc).isoformat()}")
        if date_to is not None:
            dt_to = date_to if date_to.tzinfo else date_to.replace(tzinfo=timezone.utc)
            date_conditions.append(f"created_at.lte.{dt_to.astimezone(timezone.utc).isoformat()}")
        if date_conditions:
            params["and"] = f"({','.join(date_conditions)})"

        # Review-status filters inspect the joined clinical_reviews relation safely in Python
        if review_status in ("pending", "reviewed", "referred"):
            raw_rows = await self.supabase.select("predictions", params=params)
            normalized_all = [self._normalize_row(r) for r in raw_rows]
            if review_status == "pending":
                filtered = [r for r in normalized_all if not r.get("clinical_review")]
            elif review_status == "reviewed":
                filtered = [r for r in normalized_all if r.get("clinical_review")]
            else:
                filtered = [
                    r
                    for r in normalized_all
                    if r.get("clinical_review") and r["clinical_review"].get("referral_required")
                ]
            total = len(filtered)
            offset = (page - 1) * page_size
            return filtered[offset : offset + page_size], total

        offset = (page - 1) * page_size
        params["limit"] = str(page_size)
        params["offset"] = str(offset)
        rows, total = await self.supabase.select_with_count("predictions", params=params)
        return [self._normalize_row(r) for r in rows], total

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

    async def get_dashboard_summary(
        self,
        user: AuthenticatedUser,
        activity_days: int = 30,
        tz_offset_minutes: int = 0,
    ) -> dict[str, Any]:
        """Compute accurate, doctor-scoped dashboard analytics from live DB records."""
        now_utc = datetime.now(timezone.utc)
        local_tz = timezone(timedelta(minutes=tz_offset_minutes))
        today_local = now_utc.astimezone(local_tz).date()

        # 1. Count authorized patients efficiently (limit=1 + count=exact)
        pt_params: dict[str, str] = {"select": "id", "limit": "1"}
        if user.role != UserRole.ADMIN:
            pt_params["assigned_doctor_id"] = f"eq.{user.user_id}"
        _, total_patients = await self.supabase.select_with_count("patients", params=pt_params)

        # 2. Fetch compact projection of authorized predictions for exact aggregations
        agg_params: dict[str, str] = {
            "select": "id,predicted_class,created_at,clinical_reviews(id,referral_required)",
            "order": "created_at.desc",
        }
        if user.role != UserRole.ADMIN:
            agg_params["requested_by"] = f"eq.{user.user_id}"
        agg_rows = await self.supabase.select("predictions", params=agg_params)

        total_screenings = len(agg_rows)
        screenings_this_month = 0
        pending_reviews = 0
        reviewed_cases = 0
        referred_cases = 0
        high_risk_cases = 0
        grade_dist = {str(i): 0 for i in range(5)}

        # Initialize zero-filled daily buckets for activity_days window
        start_day = today_local - timedelta(days=activity_days - 1)
        day_counts: dict[str, int] = {}
        day_labels: dict[str, str] = {}
        for offset_d in range(activity_days):
            d = start_day + timedelta(days=offset_d)
            key = d.isoformat()
            day_counts[key] = 0
            day_labels[key] = d.strftime("%b %d")

        for row in agg_rows:
            cls_id = int(row.get("predicted_class", 0))
            if str(cls_id) in grade_dist:
                grade_dist[str(cls_id)] += 1
            if cls_id >= 3:
                high_risk_cases += 1

            reviews = row.get("clinical_reviews")
            review_obj = (
                reviews[0]
                if isinstance(reviews, list) and reviews
                else (reviews if isinstance(reviews, dict) else None)
            )
            if review_obj:
                reviewed_cases += 1
                if review_obj.get("referral_required"):
                    referred_cases += 1
            else:
                pending_reviews += 1

            dt = self._parse_iso_dt(row.get("created_at"))
            if dt is not None:
                local_date = dt.astimezone(local_tz).date()
                if local_date.year == today_local.year and local_date.month == today_local.month:
                    screenings_this_month += 1
                key = local_date.isoformat()
                if key in day_counts:
                    day_counts[key] += 1

        activity_series = [
            {"date": k, "label": day_labels[k], "count": day_counts[k]}
            for k in day_counts
        ]

        # 3. Fetch latest 8 recent screenings & latest 8 high-risk (Grade 3/4) screenings
        recent_params: dict[str, str] = {
            "select": "*,retinal_images(*),patients(id,full_name,medical_record_number,assigned_doctor_id),clinical_reviews(*)",
            "order": "created_at.desc",
            "limit": "8",
        }
        high_risk_params: dict[str, str] = {
            "select": "*,retinal_images(*),patients(id,full_name,medical_record_number,assigned_doctor_id),clinical_reviews(*)",
            "predicted_class": "gte.3",
            "order": "created_at.desc",
            "limit": "8",
        }
        if user.role != UserRole.ADMIN:
            recent_params["requested_by"] = f"eq.{user.user_id}"
            high_risk_params["requested_by"] = f"eq.{user.user_id}"

        recent_raw = await self.supabase.select("predictions", params=recent_params)
        high_risk_raw = (
            await self.supabase.select("predictions", params=high_risk_params)
            if high_risk_cases > 0
            else []
        )

        # 4. Fetch appointment summary & next 5 upcoming scheduled visits gracefully
        upcoming_appointments: list[dict[str, Any]] = []
        upcoming_count = 0
        today_count = 0
        overdue_count = 0
        appointments_available = True
        try:
            appt_service = AppointmentService(self.supabase, PatientService(self.supabase))
            stats = await appt_service.get_stats_summary(user, tz_offset_minutes=tz_offset_minutes)
            upcoming_count = stats["upcoming"]
            today_count = stats["today"]
            overdue_count = stats["overdue"]
            next_items, _ = await appt_service.list_appointments(
                user=user,
                status_filter=AppointmentStatus.SCHEDULED,
                date_from=now_utc - timedelta(minutes=1),
                page=1,
                page_size=5,
                tz_offset_minutes=tz_offset_minutes,
            )
            upcoming_appointments = next_items
        except Exception:
            appointments_available = False

        return {
            "total_patients": total_patients,
            "total_screenings": total_screenings,
            "screenings_this_month": screenings_this_month,
            "pending_reviews": pending_reviews,
            "reviewed_cases": reviewed_cases,
            "referred_cases": referred_cases,
            "high_risk_cases": high_risk_cases,
            "upcoming_appointments_count": upcoming_count,
            "today_appointments_count": today_count,
            "overdue_appointments_count": overdue_count,
            "activity_days": activity_days,
            "grade_distribution": grade_dist,
            "activity_series": activity_series,
            "recent_screenings": [self._normalize_row(r) for r in recent_raw],
            "high_risk_list": [self._normalize_row(r) for r in high_risk_raw],
            "upcoming_appointments": upcoming_appointments,
            "appointments_available": appointments_available,
        }

    async def get_prediction(self, prediction_id: str, user: AuthenticatedUser) -> dict[str, Any]:
        params: dict[str, str] = {
            "id": f"eq.{prediction_id}",
            "select": "*,retinal_images(*),patients(*),clinical_reviews(*)",
            "limit": "1",
        }
        rows = await self.supabase.select("predictions", params=params)
        if not rows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Prediction record not found.",
            )
        row = rows[0]
        patient = row.get("patients") or {}
        if user.role != UserRole.ADMIN and (
            row.get("requested_by") != user.user_id
            and patient.get("assigned_doctor_id") != user.user_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view this prediction.",
            )
        normalized = self._normalize_row(row)
        img = normalized.get("retinal_image")
        if img and img.get("storage_path"):
            normalized["signed_image_url"] = await self.storage.get_image_signed_url(
                img["storage_path"]
            )
        return normalized

    async def submit_clinical_review(
        self,
        prediction_id: str,
        payload: ClinicalReviewCreateRequest,
        user: AuthenticatedUser,
    ) -> dict[str, Any]:
        prediction = await self.get_prediction(prediction_id, user)
        existing_review = prediction.get("clinical_review")

        record = {
            "prediction_id": prediction_id,
            "reviewer_id": user.user_id,
            "ai_predicted_class": prediction["predicted_class"],
            "final_grade": payload.final_grade,
            "review_status": payload.review_status.value,
            "clinical_notes": payload.clinical_notes,
            "follow_up_recommendation": payload.follow_up_recommendation,
            "referral_required": payload.referral_required,
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }

        if existing_review and existing_review.get("id"):
            updated = await self.supabase.update(
                "clinical_reviews",
                {"id": f"eq.{existing_review['id']}"},
                record,
            )
            review_row = updated[0] if updated else record
        else:
            review_row = await self.supabase.insert("clinical_reviews", record)

        if prediction.get("retinal_image_id"):
            await self.supabase.update(
                "retinal_images",
                {"id": f"eq.{prediction['retinal_image_id']}"},
                {"screening_status": ScreeningStatus.REVIEWED.value},
            )

        return review_row

    @staticmethod
    def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
        reviews = row.get("clinical_reviews")
        review_obj = reviews[0] if isinstance(reviews, list) and reviews else (reviews if isinstance(reviews, dict) else None)
        return {
            "id": row["id"],
            "retinal_image_id": row["retinal_image_id"],
            "patient_id": row["patient_id"],
            "predicted_class": row["predicted_class"],
            "predicted_label": row["predicted_label"],
            "confidence": float(row["confidence"]),
            "probabilities": row.get("probabilities") or {},
            "model_version": row.get("model_version", ""),
            "inference_time_ms": row.get("inference_time_ms"),
            "created_at": row.get("created_at"),
            "retinal_image": row.get("retinal_images"),
            "patient": row.get("patients"),
            "clinical_review": review_obj,
        }
