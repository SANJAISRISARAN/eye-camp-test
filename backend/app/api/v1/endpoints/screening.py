"""Retinal fundus upload and AI screening inference endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status

from ....core.config import Settings, get_settings
from ....core.security import AuthenticatedUser, require_doctor_or_admin
from ....models.domain import EyeSide
from ....schemas.screening import (
    BilateralScreeningResponse,
    BilateralSessionCreateRequest,
    EyeScreeningResult,
    PreviewPredictionResponse,
    ScreeningAnalyzeResponse,
)
from ....services.bilateral_screening_service import BilateralScreeningService
from ....services.inference_service import InferenceService
from ....services.patient_service import PatientService
from ....services.screening_service import ScreeningService
from ....services.storage_service import StorageService
from ....services.supabase_client import SupabaseClient, get_supabase_client
from ....utils.file_validation import read_and_validate_upload

router = APIRouter(prefix="/screening", tags=["Screening"])


def _get_screening_service(
    request: Request,
    settings: Settings = Depends(get_settings),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> ScreeningService:
    inference: InferenceService = request.app.state.inference_service
    storage = StorageService(supabase, settings)
    patients = PatientService(supabase)
    return ScreeningService(
        supabase=supabase,
        inference=inference,
        storage=storage,
        patient_service=patients,
        min_image_dimension=settings.min_image_dimension,
        max_image_dimension=settings.max_image_dimension,
        default_enable_crop=settings.enable_fundus_crop,
        default_enable_clahe=settings.enable_clahe,
        clahe_clip_limit=settings.clahe_clip_limit,
        clahe_tile_grid_size=settings.clahe_tile_grid_size,
    )


@router.post(
    "/preview-predict",
    response_model=PreviewPredictionResponse,
    summary="Run real ResNet50 screening on an image without storing it",
)
async def preview_predict(
    file: UploadFile = File(...),
    enable_crop: bool | None = Form(default=None),
    enable_clahe: bool | None = Form(default=None),
    settings: Settings = Depends(get_settings),
    _user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: ScreeningService = Depends(_get_screening_service),
) -> dict:
    raw_bytes, filename = await read_and_validate_upload(file, settings.max_upload_size_bytes)
    return service.run_preview_inference(
        raw_bytes,
        filename,
        enable_crop=enable_crop,
        enable_clahe=enable_clahe,
    )


@router.post(
    "/analyze",
    response_model=ScreeningAnalyzeResponse,
    summary="Upload fundus image to private Storage, run AI screening, and persist result",
)
async def analyze_fundus_image(
    patient_id: str = Form(...),
    eye_side: EyeSide = Form(default=EyeSide.UNKNOWN),
    notes: str | None = Form(default=None),
    enable_crop: bool | None = Form(default=None),
    enable_clahe: bool | None = Form(default=None),
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: ScreeningService = Depends(_get_screening_service),
) -> dict:
    raw_bytes, filename = await read_and_validate_upload(file, settings.max_upload_size_bytes)
    return await service.analyze_and_persist(
        raw_bytes=raw_bytes,
        filename=filename,
        content_type=file.content_type or "image/jpeg",
        patient_id=patient_id,
        eye_side=eye_side,
        notes=notes,
        user=user,
        enable_crop=enable_crop,
        enable_clahe=enable_clahe,
    )


def _get_bilateral_service(
    request: Request,
    settings: Settings = Depends(get_settings),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> BilateralScreeningService:
    screening_service = _get_screening_service(request, settings, supabase)
    storage = StorageService(supabase, settings)
    patients = PatientService(supabase)
    return BilateralScreeningService(
        supabase=supabase,
        screening_service=screening_service,
        patient_service=patients,
        storage=storage,
    )


@router.post(
    "/sessions",
    response_model=BilateralScreeningResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new bilateral (OD + OS) screening session for a patient",
)
async def create_bilateral_session(
    payload: BilateralSessionCreateRequest,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: BilateralScreeningService = Depends(_get_bilateral_service),
) -> dict:
    return await service.create_session(
        patient_id=payload.patient_id,
        notes=payload.notes,
        user=user,
    )


@router.post(
    "/{screening_id}/right-eye",
    response_model=EyeScreeningResult,
    summary="Upload and independently analyze the Right Eye (OD) image for a session",
)
async def analyze_right_eye(
    screening_id: str,
    enable_crop: bool | None = Form(default=None),
    enable_clahe: bool | None = Form(default=None),
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: BilateralScreeningService = Depends(_get_bilateral_service),
) -> dict:
    raw_bytes, filename = await read_and_validate_upload(file, settings.max_upload_size_bytes)
    return await service.analyze_eye(
        screening_id=screening_id,
        eye_side="OD",
        raw_bytes=raw_bytes,
        filename=filename,
        content_type=file.content_type or "image/jpeg",
        user=user,
        enable_crop=enable_crop,
        enable_clahe=enable_clahe,
    )


@router.post(
    "/{screening_id}/left-eye",
    response_model=EyeScreeningResult,
    summary="Upload and independently analyze the Left Eye (OS) image for a session",
)
async def analyze_left_eye(
    screening_id: str,
    enable_crop: bool | None = Form(default=None),
    enable_clahe: bool | None = Form(default=None),
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: BilateralScreeningService = Depends(_get_bilateral_service),
) -> dict:
    raw_bytes, filename = await read_and_validate_upload(file, settings.max_upload_size_bytes)
    return await service.analyze_eye(
        screening_id=screening_id,
        eye_side="OS",
        raw_bytes=raw_bytes,
        filename=filename,
        content_type=file.content_type or "image/jpeg",
        user=user,
        enable_crop=enable_crop,
        enable_clahe=enable_clahe,
    )


@router.get(
    "/{screening_id}/bilateral-results",
    response_model=BilateralScreeningResponse,
    summary="Retrieve independent OD & OS results and bilateral summary for a session",
)
async def get_bilateral_results(
    screening_id: str,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: BilateralScreeningService = Depends(_get_bilateral_service),
) -> dict:
    return await service.get_bilateral_results(screening_id=screening_id, user=user)
