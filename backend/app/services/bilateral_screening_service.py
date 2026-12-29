"""Bilateral (OD + OS) diabetic retinopathy screening session service.

Each eye is validated, quality-checked, stored unmodified, and analyzed
independently by the existing ResNet50 inference pipeline.
An unscreened eye is explicitly reported as `NOT_SCREENED` and NEVER
assigned `No DR` automatically.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status

from ml.inference.classes import CLASS_METADATA, CLASS_NAMES, NUM_CLASSES
from ..core.security import AuthenticatedUser
from ..models.domain import EyeSide, ScreeningStatus, UserRole
from .patient_service import PatientService
from .screening_service import ScreeningService
from .storage_service import StorageService
from .supabase_client import SupabaseClient

_SIDE_TO_EYE_ENUM = {
    "OD": EyeSide.RIGHT,
    "OS": EyeSide.LEFT,
}


def _not_screened_eye(screening_id: str, eye_side: str) -> dict[str, Any]:
    return {
        "id": None,
        "screening_id": screening_id,
        "eye_side": eye_side,
        "screening_status": "NOT_SCREENED",
        "retinal_image_id": None,
        "prediction_id": None,
        "image_path": None,
        "signed_image_url": None,
        "processed_image_data_url": None,
        "predicted_grade": None,
        "predicted_class": None,
        "confidence": None,
        "confidence_pct": None,
        "probabilities": None,
        "all_classes": None,
        "image_quality_status": None,
        "quality": None,
        "preprocessing": None,
        "model_version": None,
        "error_message": None,
        "created_at": None,
    }


def _expand_all_classes(
    probabilities: dict[str, float] | None,
    predicted_class: int | None,
) -> list[dict[str, Any]] | None:
    if not probabilities or predicted_class is None:
        return None
    items = []
    for idx in range(NUM_CLASSES):
        p_val = float(probabilities.get(str(idx), 0.0))
        meta = CLASS_METADATA[idx]
        items.append(
            {
                "class_id": idx,
                "label": CLASS_NAMES[idx],
                "full_name": meta["full_name"],
                "display_label": meta["display_label"],
                "severity": meta["severity"],
                "urgency": meta["urgency"],
                "probability": round(p_val, 6),
                "probability_pct": round(p_val * 100.0, 2),
                "color": meta["color"],
                "is_predicted": idx == predicted_class,
            }
        )
    return items


def _compute_bilateral_summary(
    right_eye: dict[str, Any],
    left_eye: dict[str, Any],
) -> dict[str, Any]:
    r_status = str(right_eye.get("screening_status") or "NOT_SCREENED")
    l_status = str(left_eye.get("screening_status") or "NOT_SCREENED")

    completed = [e for e in (right_eye, left_eye) if e.get("screening_status") == "COMPLETED"]
    completed_count = len(completed)
    is_complete = completed_count == 2

    if is_complete:
        overall_status = "completed"
        note = "Both Right Eye (OD) and Left Eye (OS) have been independently screened."
    elif completed_count == 1:
        missing = "Left Eye (OS)" if r_status == "COMPLETED" else "Right Eye (OD)"
        overall_status = "incomplete"
        note = f"Incomplete bilateral screening: {missing} has not been screened."
    elif r_status == "FAILED" or l_status == "FAILED":
        overall_status = "failed"
        note = "Eye screening failed; please review errors and retry with a valid fundus image."
    else:
        overall_status = "not_started"
        note = "No eyes have been screened in this session yet."

    highest_class: int | None = None
    highest_label: str | None = None
    referable: bool | None = None
    if completed:
        grades = [int(e["predicted_class"]) for e in completed if e.get("predicted_class") is not None]
        if grades:
            highest_class = max(grades)
            highest_label = f"{highest_class} — {CLASS_NAMES[highest_class]}"
            referable = highest_class >= 2

    return {
        "is_complete": is_complete,
        "completed_eyes_count": completed_count,
        "overall_status": overall_status,
        "right_eye_status": r_status,
        "left_eye_status": l_status,
        "highest_grade_class": highest_class,
        "highest_grade_label": highest_label,
        "referable_dr_detected": referable,
        "note": note,
    }


class BilateralScreeningService:
    def __init__(
        self,
        supabase: SupabaseClient,
        screening_service: ScreeningService,
        patient_service: PatientService,
        storage: StorageService,
    ) -> None:
        self.supabase = supabase
        self.screening_service = screening_service
        self.patient_service = patient_service
        self.storage = storage

    async def _get_session_authorized(
        self, screening_id: str, user: AuthenticatedUser
    ) -> dict[str, Any]:
        rows = await self.supabase.select(
            "screening_sessions",
            params={"id": f"eq.{screening_id}", "select": "*", "limit": "1"},
        )
        if not rows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screening session not found.",
            )
        session = rows[0]
        if user.role != UserRole.ADMIN and str(session.get("doctor_id")) != user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this screening session.",
            )
        return session

    async def _hydrate_eye_row(self, row: dict[str, Any]) -> dict[str, Any]:
        signed_url = None
        if row.get("image_path"):
            signed_url = await self.storage.get_image_signed_url(str(row["image_path"]))

        pred_class = row.get("predicted_class")
        probs = row.get("probabilities") if isinstance(row.get("probabilities"), dict) else None
        conf = float(row["confidence"]) if row.get("confidence") is not None else None

        return {
            "id": str(row["id"]),
            "screening_id": str(row["screening_id"]),
            "eye_side": str(row["eye_side"]),
            "screening_status": str(row.get("screening_status") or "NOT_SCREENED"),
            "retinal_image_id": str(row["retinal_image_id"]) if row.get("retinal_image_id") else None,
            "prediction_id": str(row["prediction_id"]) if row.get("prediction_id") else None,
            "image_path": row.get("image_path"),
            "signed_image_url": signed_url,
            "processed_image_data_url": None,
            "predicted_grade": row.get("predicted_grade"),
            "predicted_class": int(pred_class) if pred_class is not None else None,
            "confidence": round(conf, 6) if conf is not None else None,
            "confidence_pct": round(conf * 100.0, 2) if conf is not None else None,
            "probabilities": probs,
            "all_classes": _expand_all_classes(probs, int(pred_class) if pred_class is not None else None),
            "image_quality_status": row.get("image_quality_status"),
            "quality": None,
            "preprocessing": None,
            "model_version": row.get("model_version"),
            "error_message": row.get("error_message"),
            "created_at": str(row.get("created_at") or ""),
        }

    async def create_session(
        self,
        patient_id: str,
        notes: str | None,
        user: AuthenticatedUser,
    ) -> dict[str, Any]:
        # Explicitly verify patient exists and caller is assigned (or admin)
        await self.patient_service.get_patient(patient_id, user)

        session = await self.supabase.insert(
            "screening_sessions",
            {
                "patient_id": patient_id,
                "doctor_id": user.user_id,
                "screening_date": datetime.now(timezone.utc).isoformat(),
                "overall_status": "not_started",
                "notes": notes.strip() if notes and notes.strip() else None,
            },
        )
        sid = str(session["id"])
        right_eye = _not_screened_eye(sid, "OD")
        left_eye = _not_screened_eye(sid, "OS")
        summary = _compute_bilateral_summary(right_eye, left_eye)
        return {
            "id": sid,
            "patient_id": str(session["patient_id"]),
            "doctor_id": str(session["doctor_id"]),
            "screening_date": str(session.get("screening_date") or ""),
            "overall_status": summary["overall_status"],
            "notes": session.get("notes"),
            "created_at": str(session.get("created_at") or ""),
            "right_eye": right_eye,
            "left_eye": left_eye,
            "bilateral_summary": summary,
        }

    async def analyze_eye(
        self,
        screening_id: str,
        eye_side: str,  # 'OD' or 'OS'
        raw_bytes: bytes,
        filename: str,
        content_type: str,
        user: AuthenticatedUser,
        enable_crop: bool | None = None,
        enable_clahe: bool | None = None,
    ) -> dict[str, Any]:
        side = eye_side.upper()
        if side not in ("OD", "OS"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="eye_side must be 'OD' (Right Eye) or 'OS' (Left Eye).",
            )

        session = await self._get_session_authorized(screening_id, user)
        patient_id = str(session["patient_id"])
        eye_enum = _SIDE_TO_EYE_ENUM[side]

        if not self.screening_service.inference.predictor.is_loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    self.screening_service.inference.predictor.load_error
                    or "ResNet50 model checkpoint is not loaded."
                ),
            )

        # Validate, assess quality, optionally preprocess, and infer independently for this eye
        image_meta, quality, preprocessing_info, processed_data_url, prediction = (
            self.screening_service._prepare_and_predict(
                raw_bytes=raw_bytes,
                filename=filename,
                enable_crop=enable_crop,
                enable_clahe=enable_clahe,
            )
        )

        # Store unmodified original image privately in Supabase Storage under eye side folder
        storage_path = await self.storage.upload_retinal_image(
            patient_id=f"{patient_id}/sessions/{screening_id}/{side}",
            filename=filename,
            data=raw_bytes,
            content_type=content_type or "image/jpeg",
        )

        image_row = await self.supabase.insert(
            "retinal_images",
            {
                "patient_id": patient_id,
                "uploaded_by": user.user_id,
                "eye_side": eye_enum.value,
                "storage_path": storage_path,
                "original_filename": filename,
                "mime_type": content_type or "image/jpeg",
                "file_size_bytes": len(raw_bytes),
                "width": image_meta["width"],
                "height": image_meta["height"],
                "original_mode": image_meta["original_mode"],
                "quality_metrics": {**quality, "preprocessing": preprocessing_info},
                "quality_status": quality["status"],
                "screening_status": ScreeningStatus.ANALYZED.value,
                "capture_notes": f"Bilateral session {screening_id} ({side})",
            },
        )

        prediction_row = await self.supabase.insert(
            "predictions",
            {
                "retinal_image_id": image_row["id"],
                "patient_id": patient_id,
                "requested_by": user.user_id,
                "predicted_class": prediction["predicted_class"],
                "predicted_label": prediction["predicted_label"],
                "confidence": prediction["confidence"],
                "probabilities": prediction["probabilities"],
                "model_version": prediction["model_version"],
                "inference_time_ms": prediction["inference_time_ms"],
                "referable_dr": prediction["referable_dr"],
            },
        )

        eye_payload: dict[str, Any] = {
            "screening_id": screening_id,
            "eye_side": side,
            "retinal_image_id": image_row["id"],
            "prediction_id": prediction_row["id"],
            "image_path": storage_path,
            "predicted_grade": prediction["predicted_label"],
            "predicted_class": prediction["predicted_class"],
            "confidence": prediction["confidence"],
            "probabilities": prediction["probabilities"],
            "image_quality_status": quality["status"],
            "model_version": prediction["model_version"],
            "screening_status": "COMPLETED",
            "error_message": None,
        }

        # Enforce single OD and single OS record per session (retake updates the existing row)
        existing_eye = await self.supabase.select(
            "eye_screenings",
            params={
                "screening_id": f"eq.{screening_id}",
                "eye_side": f"eq.{side}",
                "select": "id",
                "limit": "1",
            },
        )
        if existing_eye:
            updated = await self.supabase.update(
                "eye_screenings",
                {"id": f"eq.{existing_eye[0]['id']}"},
                eye_payload,
            )
            eye_row = updated[0] if updated else {**existing_eye[0], **eye_payload}
        else:
            eye_row = await self.supabase.insert("eye_screenings", eye_payload)

        # Recompute overall bilateral status
        all_eyes = await self.supabase.select(
            "eye_screenings",
            params={"screening_id": f"eq.{screening_id}", "select": "eye_side,screening_status,predicted_class"},
        )
        r_row = next((r for r in all_eyes if r.get("eye_side") == "OD"), _not_screened_eye(screening_id, "OD"))
        l_row = next((r for r in all_eyes if r.get("eye_side") == "OS"), _not_screened_eye(screening_id, "OS"))
        summary = _compute_bilateral_summary(r_row, l_row)

        await self.supabase.update(
            "screening_sessions",
            {"id": f"eq.{screening_id}"},
            {"overall_status": summary["overall_status"]},
        )

        signed_url = await self.storage.get_image_signed_url(storage_path)
        return {
            "id": str(eye_row["id"]),
            "screening_id": screening_id,
            "eye_side": side,
            "screening_status": "COMPLETED",
            "retinal_image_id": str(image_row["id"]),
            "prediction_id": str(prediction_row["id"]),
            "image_path": storage_path,
            "signed_image_url": signed_url,
            "processed_image_data_url": processed_data_url,
            "predicted_grade": prediction["predicted_label"],
            "predicted_class": prediction["predicted_class"],
            "confidence": prediction["confidence"],
            "confidence_pct": prediction["confidence_pct"],
            "probabilities": prediction["probabilities"],
            "all_classes": prediction["all_classes"],
            "image_quality_status": quality["status"],
            "quality": quality,
            "preprocessing": preprocessing_info,
            "model_version": prediction["model_version"],
            "error_message": None,
            "created_at": str(eye_row.get("created_at") or prediction["predicted_at"]),
        }

    async def get_bilateral_results(
        self,
        screening_id: str,
        user: AuthenticatedUser,
    ) -> dict[str, Any]:
        session = await self._get_session_authorized(screening_id, user)
        rows = await self.supabase.select(
            "eye_screenings",
            params={"screening_id": f"eq.{screening_id}", "select": "*"},
        )

        raw_r = next((r for r in rows if r.get("eye_side") == "OD"), None)
        raw_l = next((r for r in rows if r.get("eye_side") == "OS"), None)

        right_eye = await self._hydrate_eye_row(raw_r) if raw_r else _not_screened_eye(screening_id, "OD")
        left_eye = await self._hydrate_eye_row(raw_l) if raw_l else _not_screened_eye(screening_id, "OS")
        summary = _compute_bilateral_summary(right_eye, left_eye)

        return {
            "id": str(session["id"]),
            "patient_id": str(session["patient_id"]),
            "doctor_id": str(session["doctor_id"]),
            "screening_date": str(session.get("screening_date") or ""),
            "overall_status": summary["overall_status"],
            "notes": session.get("notes"),
            "created_at": str(session.get("created_at") or ""),
            "right_eye": right_eye,
            "left_eye": left_eye,
            "bilateral_summary": summary,
        }
