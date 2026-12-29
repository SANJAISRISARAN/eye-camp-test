"""Pydantic v2 request and response schemas for follow-up appointments."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..models.domain import AppointmentStatus


def _ensure_timezone_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(
            "appointment_date must include a timezone offset (e.g. 'Z' or '+05:30')."
        )
    return dt.astimezone(timezone.utc)


def _strip_required_text(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) < 2:
        raise ValueError("Reason must be at least 2 non-whitespace characters.")
    return cleaned


class AppointmentCreateRequest(BaseModel):
    """Payload to schedule a follow-up appointment.

    `doctor_id` is intentionally forbidden — the backend derives it exclusively
    from the authenticated doctor's JWT profile.
    """

    model_config = ConfigDict(extra="forbid")

    patient_id: UUID
    prediction_id: UUID | None = None
    appointment_date: datetime
    reason: str = Field(..., min_length=2, max_length=255)
    notes: str | None = Field(default=None, max_length=3000)

    @field_validator("appointment_date")
    @classmethod
    def validate_date_tz(cls, value: datetime) -> datetime:
        return _ensure_timezone_aware(value)  # type: ignore[return-value]

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        return _strip_required_text(value)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AppointmentUpdateRequest(BaseModel):
    """Payload to edit, reschedule, cancel, or update status of an appointment.

    `doctor_id` and `patient_id` are intentionally forbidden so ownership
    cannot be reassigned by clients.
    """

    model_config = ConfigDict(extra="forbid")

    appointment_date: datetime | None = None
    reason: str | None = Field(default=None, min_length=2, max_length=255)
    notes: str | None = Field(default=None, max_length=3000)
    status: AppointmentStatus | None = None
    prediction_id: UUID | None = None

    @field_validator("appointment_date")
    @classmethod
    def validate_date_tz(cls, value: datetime | None) -> datetime | None:
        return _ensure_timezone_aware(value)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required_text(value)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AppointmentPatientSummary(BaseModel):
    id: str
    full_name: str
    medical_record_number: str
    assigned_doctor_id: str | None = None
    phone: str | None = None
    email: str | None = None


class AppointmentDoctorSummary(BaseModel):
    id: str
    full_name: str = ""
    email: str | None = None
    specialization: str | None = None


class AppointmentPredictionSummary(BaseModel):
    id: str
    predicted_class: int
    predicted_label: str
    confidence: float
    created_at: datetime | None = None


class AppointmentResponse(BaseModel):
    id: str
    patient_id: str
    doctor_id: str
    prediction_id: str | None = None
    appointment_date: datetime
    reason: str
    notes: str | None = None
    status: AppointmentStatus
    is_overdue: bool = False
    is_today: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
    patient: AppointmentPatientSummary | dict[str, Any] | None = None
    doctor: AppointmentDoctorSummary | dict[str, Any] | None = None
    prediction: AppointmentPredictionSummary | dict[str, Any] | None = None


class AppointmentStatsResponse(BaseModel):
    total: int
    scheduled: int
    today: int
    upcoming: int
    overdue: int
    completed: int
    cancelled: int
    missed: int
