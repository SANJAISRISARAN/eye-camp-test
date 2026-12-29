"""Retinal image screening & inference schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from ..models.domain import EyeSide


class ClassProbability(BaseModel):
    class_id: int
    label: str
    full_name: str
    display_label: str
    severity: str
    urgency: str
    probability: float
    probability_pct: float
    color: str
    is_predicted: bool


class ImageQualityMetrics(BaseModel):
    width: int
    height: int
    mean_brightness: float
    contrast_std: float
    dark_pixel_pct: float
    fov_coverage_pct: float | None = None
    fov_bbox: list[int] | None = None
    underexposed_pct: float | None = None
    overexposed_pct: float | None = None
    sharpness_score: float | None = None
    fundus_validity: str | None = None
    is_likely_fundus: bool | None = None
    status: str  # 'acceptable' | 'warning' | 'unsuitable'
    notes: list[str]
    thresholds_note: str | None = None


class PreprocessingInfo(BaseModel):
    enable_crop_requested: bool
    crop_applied: bool
    crop_reason: str
    crop_box: list[int] | None = None
    aspect_preserved: bool
    enable_clahe_requested: bool
    clahe_applied: bool
    clahe_clip_limit: float | None = None
    clahe_tile_grid_size: int | None = None
    original_dimensions: str
    processed_dimensions: str
    preprocessing_time_ms: float


class InferenceResult(BaseModel):
    predicted_class: int
    predicted_label: str
    predicted_full_name: str
    display_label: str
    severity: str
    urgency: str
    referable_dr: bool
    confidence: float
    confidence_pct: float
    probabilities: dict[str, float]
    all_classes: list[ClassProbability]
    summary: str
    recommendation: str
    typical_findings: str
    model_version: str
    inference_time_ms: float
    predicted_at: str
    disclaimer: str


class PreviewPredictionResponse(BaseModel):
    filename: str
    format: str
    original_mode: str
    dimensions: str
    quality: ImageQualityMetrics
    preprocessing: PreprocessingInfo
    processed_image_data_url: str | None = None
    prediction: InferenceResult


class ScreeningAnalyzeResponse(BaseModel):
    retinal_image_id: str
    prediction_id: str
    patient_id: str
    eye_side: EyeSide
    storage_path: str
    signed_image_url: str | None = None
    quality: ImageQualityMetrics
    preprocessing: PreprocessingInfo
    processed_image_data_url: str | None = None
    prediction: InferenceResult
    image_metadata: dict[str, Any]


# ---------------------------------------------------------------------------
# Bilateral Screening (OD / OS) Schemas
# ---------------------------------------------------------------------------

class BilateralSessionCreateRequest(BaseModel):
    patient_id: str
    notes: str | None = None


class EyeScreeningResult(BaseModel):
    id: str | None = None
    screening_id: str
    eye_side: str  # 'OD' or 'OS'
    screening_status: str  # NOT_SCREENED | IMAGE_UPLOADED | PROCESSING | COMPLETED | FAILED
    retinal_image_id: str | None = None
    prediction_id: str | None = None
    image_path: str | None = None
    signed_image_url: str | None = None
    processed_image_data_url: str | None = None
    predicted_grade: str | None = None
    predicted_class: int | None = None
    confidence: float | None = None
    confidence_pct: float | None = None
    probabilities: dict[str, float] | None = None
    all_classes: list[ClassProbability] | None = None
    image_quality_status: str | None = None
    quality: ImageQualityMetrics | None = None
    preprocessing: PreprocessingInfo | None = None
    model_version: str | None = None
    error_message: str | None = None
    created_at: str | None = None
    disclaimer: str = (
        "AI-assisted screening support only. This result is not a confirmed "
        "medical diagnosis and must be reviewed by a qualified ophthalmologist."
    )


class BilateralSummary(BaseModel):
    is_complete: bool
    completed_eyes_count: int
    overall_status: str  # not_started | incomplete | completed | failed
    right_eye_status: str
    left_eye_status: str
    highest_grade_class: int | None = None
    highest_grade_label: str | None = None
    referable_dr_detected: bool | None = None
    note: str


class BilateralScreeningResponse(BaseModel):
    id: str
    patient_id: str
    doctor_id: str
    screening_date: str
    overall_status: str
    notes: str | None = None
    created_at: str | None = None
    right_eye: EyeScreeningResult
    left_eye: EyeScreeningResult
    bilateral_summary: BilateralSummary

