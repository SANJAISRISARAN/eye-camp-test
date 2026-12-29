"""Follow-up & appointment management REST endpoints."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from ....core.security import AuthenticatedUser, require_doctor_or_admin
from ....models.domain import AppointmentStatus
from ....schemas.appointment import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentStatsResponse,
    AppointmentUpdateRequest,
)
from ....schemas.common import MessageResponse, PaginatedResponse
from ....services.appointment_service import AppointmentService
from ....services.patient_service import PatientService
from ....services.supabase_client import SupabaseClient, get_supabase_client
from ....utils.responses import paginate

router = APIRouter(prefix="/appointments", tags=["Appointments"])
patient_appointments_router = APIRouter(prefix="/patients", tags=["Appointments"])


def _get_appointment_service(
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> AppointmentService:
    patient_service = PatientService(supabase)
    return AppointmentService(supabase, patient_service)


@router.get(
    "/stats/summary",
    response_model=AppointmentStatsResponse,
    summary="Appointment dashboard counts scoped to the current doctor (or all for admin)",
)
async def get_appointment_stats(
    tz_offset_minutes: int = Query(
        default=0,
        ge=-840,
        le=840,
        description="Client UTC offset in minutes for accurate 'today' calculation",
    ),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> dict:
    return await service.get_stats_summary(user, tz_offset_minutes=tz_offset_minutes)


@router.post(
    "",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a follow-up appointment (active doctors only)",
)
async def create_appointment(
    payload: AppointmentCreateRequest,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> dict:
    return await service.create_appointment(payload, user)


@router.get(
    "",
    response_model=PaginatedResponse[AppointmentResponse],
    summary="List follow-up appointments with search, status, and date filters",
)
async def list_appointments(
    search: str | None = Query(default=None, description="Search patient name, MRN, or reason"),
    status_filter: AppointmentStatus | None = Query(default=None, alias="status"),
    patient_id: UUID | None = Query(default=None),
    doctor_id: UUID | None = Query(default=None, description="Admin-only filter by doctor ID"),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> dict:
    items, total = await service.list_appointments(
        user=user,
        search=search,
        status_filter=status_filter,
        patient_id=patient_id,
        doctor_id=doctor_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
        tz_offset_minutes=tz_offset_minutes,
    )
    return paginate(items, total, page, page_size)


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse,
    summary="Get a single appointment with patient, doctor, and linked prediction",
)
async def get_appointment(
    appointment_id: UUID,
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> dict:
    return await service.get_appointment(
        appointment_id, user, tz_offset_minutes=tz_offset_minutes
    )


@router.patch(
    "/{appointment_id}",
    response_model=AppointmentResponse,
    summary="Edit, reschedule, cancel, or update appointment status",
)
async def update_appointment(
    appointment_id: UUID,
    payload: AppointmentUpdateRequest,
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> dict:
    return await service.update_appointment(
        appointment_id, payload, user, tz_offset_minutes=tz_offset_minutes
    )


@router.delete(
    "/{appointment_id}",
    response_model=MessageResponse,
    summary="Delete an appointment record",
)
async def delete_appointment(
    appointment_id: UUID,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> dict:
    await service.delete_appointment(appointment_id, user)
    return {"message": "Appointment deleted successfully."}


@patient_appointments_router.get(
    "/{patient_id}/appointments",
    response_model=list[AppointmentResponse],
    summary="List follow-up appointment history for a specific patient",
)
async def list_patient_appointments(
    patient_id: UUID,
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: AppointmentService = Depends(_get_appointment_service),
) -> list[dict]:
    return await service.list_patient_appointments(
        patient_id, user, tz_offset_minutes=tz_offset_minutes
    )
