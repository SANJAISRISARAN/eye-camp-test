"""Patient CRUD schemas."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field

from ..models.domain import Sex


class PatientCreateRequest(BaseModel):
    medical_record_number: str = Field(..., min_length=2, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: date | None = None
    sex: Sex = Sex.UNDISCLOSED
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    diabetes_type: str | None = Field(default=None, max_length=40)
    diabetes_duration_years: float | None = Field(default=None, ge=0, le=120)
    notes: str | None = Field(default=None, max_length=2000)


class PatientUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    date_of_birth: date | None = None
    sex: Sex | None = None
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    diabetes_type: str | None = Field(default=None, max_length=40)
    diabetes_duration_years: float | None = Field(default=None, ge=0, le=120)
    notes: str | None = Field(default=None, max_length=2000)


class PatientResponse(BaseModel):
    id: str
    medical_record_number: str
    full_name: str
    date_of_birth: date | None = None
    sex: Sex = Sex.UNDISCLOSED
    phone: str | None = None
    email: str | None = None
    diabetes_type: str | None = None
    diabetes_duration_years: float | None = None
    notes: str | None = None
    assigned_doctor_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
