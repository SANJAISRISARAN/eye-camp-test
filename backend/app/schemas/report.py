"""Screening PDF report schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ReportCreateRequest(BaseModel):
    prediction_id: str
    include_probabilities: bool = True
    additional_notes: str | None = Field(default=None, max_length=1500)


class ReportResponse(BaseModel):
    id: str
    prediction_id: str
    patient_id: str
    generated_by: str
    report_number: str
    storage_path: str | None = None
    signed_download_url: str | None = None
    created_at: datetime | None = None
