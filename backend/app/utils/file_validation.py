"""Upload validation utilities for retinal fundus images."""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from ml.preprocessing.image_validator import SUPPORTED_EXTENSIONS

ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/bmp",
        "image/tiff",
        "image/webp",
        "application/octet-stream",  # Some clients send generic octet-stream; PIL verifies bytes.
    }
)


async def read_and_validate_upload(
    upload: UploadFile,
    max_size_bytes: int,
) -> tuple[bytes, str]:
    """Validate uploaded filename, MIME header, and size, then return raw bytes."""
    filename = Path(upload.filename or "fundus_image.png").name
    ext = Path(filename).suffix.lower()

    if ext and ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {allowed}.",
        )

    if upload.content_type and upload.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{upload.content_type}'. Upload an image file.",
        )

    raw_bytes = await upload.read(max_size_bytes + 1)
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes).",
        )
    if len(raw_bytes) > max_size_bytes:
        max_mb = round(max_size_bytes / (1024 * 1024), 1)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed upload size of {max_mb} MB.",
        )

    return raw_bytes, filename
