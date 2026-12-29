"""Domain enumerations shared across schemas, services, and API routes."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    DOCTOR = "doctor"
    ADMIN = "admin"


class Sex(StrEnum):
    FEMALE = "female"
    MALE = "male"
    OTHER = "other"
    UNDISCLOSED = "undisclosed"


class EyeSide(StrEnum):
    LEFT = "left"
    RIGHT = "right"
    UNKNOWN = "unknown"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    OVERRIDDEN = "overridden"
    INCONCLUSIVE = "inconclusive"


class ScreeningStatus(StrEnum):
    UPLOADED = "uploaded"
    ANALYZED = "analyzed"
    REVIEWED = "reviewed"
    FAILED = "failed"


class AppointmentStatus(StrEnum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    MISSED = "missed"

