"""End-to-end screening workflow: validate -> quality -> upload -> infer -> persist."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from ml.preprocessing.fundus_processing import encode_preview_data_url, run_fundus_pipeline
from ml.preprocessing.image_validator import load_and_validate_image
from ml.preprocessing.quality import compute_fundus_quality_metrics
from ..core.security import AuthenticatedUser
from ..models.domain import EyeSide, ScreeningStatus
from .inference_service import InferenceService
from .patient_service import PatientService
from .storage_service import StorageService
from .supabase_client import SupabaseClient


class ScreeningService:
    def __init__(
        self,
        supabase: SupabaseClient,
        inference: InferenceService,
        storage: StorageService,
        patient_service: PatientService,
        min_image_dimension: int = 128,
        max_image_dimension: int = 8192,
        default_enable_crop: bool = False,
        default_enable_clahe: bool = False,
        clahe_clip_limit: float = 1.5,
        clahe_tile_grid_size: int = 8,
    ) -> None:
        self.supabase = supabase
        self.inference = inference
        self.storage = storage
        self.patient_service = patient_service
        self.min_image_dimension = min_image_dimension
        self.max_image_dimension = max_image_dimension
        self.default_enable_crop = default_enable_crop
        self.default_enable_clahe = default_enable_clahe
        self.clahe_clip_limit = clahe_clip_limit
        self.clahe_tile_grid_size = clahe_tile_grid_size

    def _prepare_and_predict(
        self,
        raw_bytes: bytes,
        filename: str,
        enable_crop: bool | None = None,
        enable_clahe: bool | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], str, dict[str, Any]]:
        """Validate, assess quality, optionally crop/CLAHE, and run ResNet50 inference.

        Never suppresses uncertain predictions when image quality is warning/unsuitable.
        """
        try:
            rgb_image, image_meta = load_and_validate_image(
                raw_bytes,
                filename=filename,
                min_dimension=self.min_image_dimension,
                max_dimension=self.max_image_dimension,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        quality = compute_fundus_quality_metrics(rgb_image)

        use_crop = self.default_enable_crop if enable_crop is None else enable_crop
        use_clahe = self.default_enable_clahe if enable_clahe is None else enable_clahe

        processed_image, preprocessing_info = run_fundus_pipeline(
            rgb_image,
            enable_crop=use_crop,
            enable_clahe=use_clahe,
            clahe_clip_limit=self.clahe_clip_limit,
            clahe_tile_grid_size=self.clahe_tile_grid_size,
        )
        processed_data_url = encode_preview_data_url(processed_image)
        prediction = self.inference.predict(processed_image)

        return image_meta, quality, preprocessing_info, processed_data_url, prediction

    def run_preview_inference(
        self,
        raw_bytes: bytes,
        filename: str,
        enable_crop: bool | None = None,
        enable_clahe: bool | None = None,
    ) -> dict[str, Any]:
        """Validate image and run real ResNet50 inference without persisting to DB."""
        image_meta, quality, preprocessing_info, processed_data_url, prediction = (
            self._prepare_and_predict(
                raw_bytes=raw_bytes,
                filename=filename,
                enable_crop=enable_crop,
                enable_clahe=enable_clahe,
            )
        )

        return {
            "filename": image_meta["filename"],
            "format": image_meta["format"],
            "original_mode": image_meta["original_mode"],
            "dimensions": image_meta["dimensions"],
            "quality": quality,
            "preprocessing": preprocessing_info,
            "processed_image_data_url": processed_data_url,
            "prediction": prediction,
        }

    async def analyze_and_persist(
        self,
        raw_bytes: bytes,
        filename: str,
        content_type: str,
        patient_id: str,
        eye_side: EyeSide,
        notes: str | None,
        user: AuthenticatedUser,
        enable_crop: bool | None = None,
        enable_clahe: bool | None = None,
    ) -> dict[str, Any]:
        """Run full clinical screening workflow backed by Supabase Storage & PostgreSQL.

        Always preserves the ORIGINAL uploaded image unchanged in private Supabase Storage.
        """
        # Ensure caller can access the patient before storing or analyzing
        await self.patient_service.get_patient(patient_id, user)

        # Ensure real model checkpoint is loaded before creating orphaned storage objects
        if not self.inference.predictor.is_loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    self.inference.predictor.load_error
                    or "ResNet50 model checkpoint is not loaded."
                ),
            )

        image_meta, quality, preprocessing_info, processed_data_url, prediction = (
            self._prepare_and_predict(
                raw_bytes=raw_bytes,
                filename=filename,
                enable_crop=enable_crop,
                enable_clahe=enable_clahe,
            )
        )

        # Store original unmodified upload for clinical review
        storage_path = await self.storage.upload_retinal_image(
            patient_id=patient_id,
            filename=filename,
            data=raw_bytes,
            content_type=content_type or "image/jpeg",
        )

        # Store extended quality + preprocessing metadata in existing JSONB column
        stored_quality_metrics = {
            **quality,
            "preprocessing": preprocessing_info,
        }

        image_row = await self.supabase.insert(
            "retinal_images",
            {
                "patient_id": patient_id,
                "uploaded_by": user.user_id,
                "eye_side": eye_side.value,
                "storage_path": storage_path,
                "original_filename": filename,
                "mime_type": content_type or "image/jpeg",
                "file_size_bytes": len(raw_bytes),
                "width": image_meta["width"],
                "height": image_meta["height"],
                "original_mode": image_meta["original_mode"],
                "quality_metrics": stored_quality_metrics,
                "quality_status": quality["status"],
                "screening_status": ScreeningStatus.ANALYZED.value,
                "capture_notes": notes,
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

        signed_url = await self.storage.get_image_signed_url(storage_path)

        return {
            "retinal_image_id": image_row["id"],
            "prediction_id": prediction_row["id"],
            "patient_id": patient_id,
            "eye_side": eye_side,
            "storage_path": storage_path,
            "signed_image_url": signed_url,
            "quality": quality,
            "preprocessing": preprocessing_info,
            "processed_image_data_url": processed_data_url,
            "prediction": prediction,
            "image_metadata": image_meta,
        }
