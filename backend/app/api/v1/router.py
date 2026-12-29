"""Main API v1 router combining all feature endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ...core.config import get_settings
from ...schemas.common import HealthResponse
from ...services.inference_service import InferenceService
from .endpoints import appointments, auth, patients, predictions, reports, screening

api_router = APIRouter()


@api_router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check(request: Request) -> dict:
    settings = get_settings()
    inference: InferenceService = request.app.state.inference_service
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "model": inference.get_status(),
        "supabase_configured": settings.is_supabase_configured,
    }


api_router.include_router(auth.router)
api_router.include_router(patients.router)
api_router.include_router(appointments.router)
api_router.include_router(appointments.patient_appointments_router)
api_router.include_router(screening.router)
api_router.include_router(predictions.router)
api_router.include_router(reports.router)
