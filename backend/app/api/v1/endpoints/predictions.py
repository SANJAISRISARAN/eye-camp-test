"""Prediction history, clinical review, model status, and evaluation endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ml.evaluation.metrics_loader import load_evaluation_summary
from ml.inference.classes import CLASS_METADATA, NUM_CLASSES
from ....core.config import Settings, get_settings
from ....core.security import AuthenticatedUser, require_doctor_or_admin
from ....schemas.common import PaginatedResponse
from ....schemas.prediction import (
    ClinicalReviewCreateRequest,
    ClinicalReviewResponse,
    DoctorDashboardSummaryResponse,
    PredictionRecordResponse,
)
from ....services.inference_service import InferenceService
from ....services.prediction_service import PredictionService
from ....services.storage_service import StorageService
from ....services.supabase_client import SupabaseClient, get_supabase_client
from ....utils.responses import paginate

router = APIRouter(prefix="/predictions", tags=["Predictions & Reviews"])


def _get_prediction_service(
    settings: Settings = Depends(get_settings),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> PredictionService:
    storage = StorageService(supabase, settings)
    return PredictionService(supabase, storage)


@router.get("/model-status", summary="Get live ResNet50 checkpoint load status")
async def get_model_status(request: Request) -> dict:
    inference: InferenceService = request.app.state.inference_service
    return inference.get_status()


@router.get("/classes", summary="Get canonical 5-class DR definitions")
async def get_dr_classes() -> dict:
    return {
        "num_classes": NUM_CLASSES,
        "classes": [CLASS_METADATA[i] for i in range(NUM_CLASSES)],
    }


@router.get("/evaluation", summary="Get saved test-set evaluation metrics (if present)")
async def get_evaluation_metrics() -> dict:
    return load_evaluation_summary()


@router.get(
    "/dashboard/summary",
    response_model=DoctorDashboardSummaryResponse,
    summary="Get real-time doctor-scoped dashboard analytics and recent activity",
)
async def get_dashboard_summary(
    activity_days: int = Query(default=30, description="Activity window in days (7, 30, or 90)"),
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PredictionService = Depends(_get_prediction_service),
) -> dict:
    if activity_days not in (7, 30, 90):
        raise HTTPException(
            status_code=422,
            detail="activity_days must be one of: 7, 30, 90.",
        )
    return await service.get_dashboard_summary(
        user=user,
        activity_days=activity_days,
        tz_offset_minutes=tz_offset_minutes,
    )


@router.get(
    "",
    response_model=PaginatedResponse[PredictionRecordResponse],
    summary="List screening prediction history",
)
async def list_predictions(
    patient_id: str | None = Query(default=None),
    predicted_class: int | None = Query(default=None, ge=0, le=4),
    min_class: int | None = Query(default=None, ge=0, le=4),
    review_status: Literal["pending", "reviewed", "referred"] | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PredictionService = Depends(_get_prediction_service),
) -> dict:
    items, total = await service.list_predictions(
        user,
        patient_id=patient_id,
        predicted_class=predicted_class,
        min_class=min_class,
        review_status=review_status,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return paginate(items, total, page, page_size)


@router.get(
    "/{prediction_id}",
    response_model=PredictionRecordResponse,
    summary="Get a prediction record with image URL and clinical review",
)
async def get_prediction(
    prediction_id: str,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PredictionService = Depends(_get_prediction_service),
) -> dict:
    return await service.get_prediction(prediction_id, user)


@router.post(
    "/{prediction_id}/review",
    response_model=ClinicalReviewResponse,
    summary="Submit or update ophthalmologist clinical review for a prediction",
)
async def submit_review(
    prediction_id: str,
    payload: ClinicalReviewCreateRequest,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PredictionService = Depends(_get_prediction_service),
) -> dict:
    return await service.submit_clinical_review(prediction_id, payload, user)
