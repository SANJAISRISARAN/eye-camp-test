"""Patient management CRUD endpoints (Doctors & Admins)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from ....core.security import AuthenticatedUser, require_doctor_or_admin
from ....schemas.common import MessageResponse, PaginatedResponse
from ....schemas.patient import PatientCreateRequest, PatientResponse, PatientUpdateRequest
from ....services.patient_service import PatientService
from ....services.supabase_client import SupabaseClient, get_supabase_client
from ....utils.responses import paginate

router = APIRouter(prefix="/patients", tags=["Patients"])


def _get_patient_service(supabase: SupabaseClient = Depends(get_supabase_client)) -> PatientService:
    return PatientService(supabase)


@router.get(
    "",
    response_model=PaginatedResponse[PatientResponse],
    summary="List patients visible to the authenticated user",
)
async def list_patients(
    search: str | None = Query(default=None, description="Filter by name or MRN"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PatientService = Depends(_get_patient_service),
) -> dict:
    items, total = await service.list_patients(user, search=search, page=page, page_size=page_size)
    return paginate(items, total, page, page_size)


@router.post(
    "",
    response_model=PatientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new patient",
)
async def create_patient(
    payload: PatientCreateRequest,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PatientService = Depends(_get_patient_service),
) -> dict:
    return await service.create_patient(payload, user)


@router.get("/{patient_id}", response_model=PatientResponse, summary="Get a single patient")
async def get_patient(
    patient_id: str,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PatientService = Depends(_get_patient_service),
) -> dict:
    return await service.get_patient(patient_id, user)


@router.patch("/{patient_id}", response_model=PatientResponse, summary="Update patient details")
async def update_patient(
    patient_id: str,
    payload: PatientUpdateRequest,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PatientService = Depends(_get_patient_service),
) -> dict:
    return await service.update_patient(patient_id, payload, user)


@router.delete(
    "/{patient_id}",
    response_model=MessageResponse,
    summary="Delete a patient record",
)
async def delete_patient(
    patient_id: str,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: PatientService = Depends(_get_patient_service),
) -> dict:
    await service.delete_patient(patient_id, user)
    return {"message": "Patient record deleted successfully."}
