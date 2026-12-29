"""Authentication, profile, and admin user-management schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from ..models.domain import UserRole


class ProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str = ""
    role: UserRole = UserRole.DOCTOR
    specialization: str | None = None
    license_number: str | None = None
    clinic_name: str | None = None
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    specialization: str | None = Field(default=None, max_length=120)
    license_number: str | None = Field(default=None, max_length=80)
    clinic_name: str | None = Field(default=None, max_length=150)


class AdminRoleUpdateRequest(BaseModel):
    role: UserRole
    is_active: bool | None = None


class AdminStatsResponse(BaseModel):
    total_users: int
    total_doctors: int
    total_admins: int
    total_patients: int
    total_images: int
    total_predictions: int
    total_reviews: int
    total_reports: int
    grade_distribution: dict[str, int]
    referable_count: int
