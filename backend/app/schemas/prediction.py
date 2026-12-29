"""Prediction history and clinical review schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from ..models.domain import ReviewStatus


class ClinicalReviewCreateRequest(BaseModel):
    final_grade: int = Field(..., ge=0, le=4, description="Clinician-confirmed DR grade (0–4)")
    review_status: ReviewStatus = ReviewStatus.CONFIRMED
    clinical_notes: str | None = Field(default=None, max_length=3000)
    follow_up_recommendation: str | None = Field(default=None, max_length=1000)
    referral_required: bool = False


class ClinicalReviewResponse(BaseModel):
    id: str
    prediction_id: str
    reviewer_id: str
    ai_predicted_class: int
    final_grade: int
    review_status: ReviewStatus
    clinical_notes: str | None = None
    follow_up_recommendation: str | None = None
    referral_required: bool = False
    reviewed_at: datetime | None = None


class PredictionRecordResponse(BaseModel):
    id: str
    retinal_image_id: str
    patient_id: str
    predicted_class: int
    predicted_label: str
    confidence: float
    probabilities: dict[str, Any]
    model_version: str
    inference_time_ms: float | None = None
    created_at: datetime | None = None
    retinal_image: dict[str, Any] | None = None
    patient: dict[str, Any] | None = None
    clinical_review: dict[str, Any] | None = None
    signed_image_url: str | None = None


class ActivityPoint(BaseModel):
    date: str
    label: str
    count: int


class DoctorDashboardSummaryResponse(BaseModel):
    total_patients: int
    total_screenings: int
    screenings_this_month: int
    pending_reviews: int
    reviewed_cases: int
    referred_cases: int
    high_risk_cases: int
    upcoming_appointments_count: int
    today_appointments_count: int
    overdue_appointments_count: int
    activity_days: int
    grade_distribution: dict[str, int]
    activity_series: list[ActivityPoint]
    recent_screenings: list[PredictionRecordResponse]
    high_risk_list: list[PredictionRecordResponse]
    upcoming_appointments: list[dict[str, Any]]
    appointments_available: bool = True

