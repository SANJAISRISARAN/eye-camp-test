"""Private Supabase Storage helpers for retinal fundus images and PDF reports."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from ..core.config import Settings
from .supabase_client import SupabaseClient

_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def _sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    return _SAFE_NAME_RE.sub("_", base)[:100] or "file"


class StorageService:
    """Manages private uploads and time-limited signed URLs."""

    def __init__(self, supabase: SupabaseClient, settings: Settings) -> None:
        self.supabase = supabase
        self.images_bucket = settings.supabase_images_bucket
        self.reports_bucket = settings.supabase_reports_bucket
        self.expiry = settings.signed_url_expiry_seconds

    async def upload_retinal_image(
        self,
        patient_id: str,
        filename: str,
        data: bytes,
        content_type: str,
    ) -> str:
        safe = _sanitize_filename(filename)
        object_path = f"patients/{patient_id}/{uuid.uuid4().hex}_{safe}"
        return await self.supabase.upload_file(
            bucket=self.images_bucket,
            object_path=object_path,
            data=data,
            content_type=content_type,
        )

    async def get_image_signed_url(self, storage_path: str) -> str | None:
        return await self.supabase.create_signed_url(
            bucket=self.images_bucket,
            object_path=storage_path,
            expires_in=self.expiry,
        )

    async def upload_report_pdf(
        self,
        patient_id: str,
        report_number: str,
        pdf_bytes: bytes,
    ) -> str:
        safe = _sanitize_filename(f"{report_number}.pdf")
        object_path = f"reports/{patient_id}/{safe}"
        return await self.supabase.upload_file(
            bucket=self.reports_bucket,
            object_path=object_path,
            data=pdf_bytes,
            content_type="application/pdf",
            upsert=True,
        )

    async def get_report_signed_url(self, storage_path: str) -> str | None:
        return await self.supabase.create_signed_url(
            bucket=self.reports_bucket,
            object_path=storage_path,
            expires_in=self.expiry,
        )
