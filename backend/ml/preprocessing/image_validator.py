"""Safe retinal image decoding, validation, EXIF normalization, and RGB conversion.

Migrated from legacy Streamlit `model.py`.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, BinaryIO, Union

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
)
SUPPORTED_PIL_FORMATS: frozenset[str] = frozenset(
    {"JPEG", "PNG", "BMP", "TIFF", "WEBP"}
)


def convert_to_rgb(image: Image.Image) -> Image.Image:
    """Convert any PIL image mode cleanly into an 8-bit RGB image.

    Transparent channels are composited over black to match fundus border padding.
    """
    if image.mode == "RGB":
        return image

    if image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    ):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (0, 0, 0))
        background.paste(rgba, mask=rgba.split()[3])
        return background

    if image.mode in ("I;16", "I;16L", "I;16B", "I"):
        arr = np.array(image, dtype=np.float32)
        arr_min, arr_max = float(arr.min()), float(arr.max())
        if arr_max > arr_min:
            arr = (arr - arr_min) / (arr_max - arr_min) * 255.0
        else:
            arr = np.zeros_like(arr)
        gray_u8 = np.clip(arr, 0, 255).astype(np.uint8)
        return Image.fromarray(gray_u8, mode="L").convert("RGB")

    return image.convert("RGB")


def load_and_validate_image(
    source: Union[bytes, str, Path, BinaryIO, Image.Image],
    filename: str | None = None,
    min_dimension: int = 128,
    max_dimension: int = 8192,
) -> tuple[Image.Image, dict[str, Any]]:
    """Decode, validate, and convert an uploaded retinal image to RGB.

    Raises:
        ValueError: With a clean user-facing error message if validation fails.
    """
    inferred_name = filename or "uploaded_image"
    file_size_bytes: int | None = None

    try:
        if isinstance(source, Image.Image):
            raw_img = source.copy()
            img_format = (raw_img.format or "PNG").upper()
        elif isinstance(source, (str, Path)):
            path = Path(source)
            inferred_name = filename or path.name
            if not path.is_file():
                raise ValueError(f"Image file not found: '{inferred_name}'.")
            raw_bytes = path.read_bytes()
            file_size_bytes = len(raw_bytes)
            if not raw_bytes:
                raise ValueError(f"'{inferred_name}' is empty (0 bytes).")
            raw_img = Image.open(io.BytesIO(raw_bytes))
            raw_img.load()
            img_format = (raw_img.format or path.suffix.lstrip(".")).upper()
        else:
            if isinstance(source, bytes):
                raw_bytes = source
            else:
                if hasattr(source, "seek"):
                    source.seek(0)
                raw_bytes = source.read()
                if hasattr(source, "name") and filename is None:
                    inferred_name = str(source.name)
            file_size_bytes = len(raw_bytes)
            if not raw_bytes:
                raise ValueError(f"'{inferred_name}' is empty (0 bytes).")
            raw_img = Image.open(io.BytesIO(raw_bytes))
            raw_img.load()
            img_format = (raw_img.format or "UNKNOWN").upper()
    except UnidentifiedImageError as exc:
        raise ValueError(
            f"'{inferred_name}' is not a valid image file. "
            "Upload a JPG, PNG, BMP, TIFF, or WebP retinal fundus image."
        ) from exc
    except OSError as exc:
        raise ValueError(
            f"'{inferred_name}' appears corrupted or truncated and could not be decoded."
        ) from exc

    if img_format != "UNKNOWN" and img_format not in SUPPORTED_PIL_FORMATS:
        raise ValueError(
            f"Unsupported image format '{img_format}'. Allowed: JPEG, PNG, BMP, TIFF, WebP."
        )

    original_mode = raw_img.mode
    raw_img = ImageOps.exif_transpose(raw_img)
    width, height = raw_img.size

    if width <= 0 or height <= 0:
        raise ValueError(f"'{inferred_name}' has invalid dimensions ({width}x{height}).")
    if min(width, height) < min_dimension:
        raise ValueError(
            f"'{inferred_name}' resolution ({width}x{height}) is too small. "
            f"Minimum required size is {min_dimension}px on the shortest side."
        )
    if max(width, height) > max_dimension:
        raise ValueError(
            f"'{inferred_name}' exceeds maximum allowed dimension ({max_dimension}px)."
        )

    rgb_image = convert_to_rgb(raw_img)
    fundus_check = assess_fundus_validity(rgb_image)
    metadata: dict[str, Any] = {
        "filename": inferred_name,
        "format": img_format,
        "original_mode": original_mode,
        "converted_mode": rgb_image.mode,
        "width": width,
        "height": height,
        "dimensions": f"{width}x{height}",
        "file_size_bytes": file_size_bytes,
        "fundus_validity": fundus_check,
    }
    return rgb_image, metadata


def assess_fundus_validity(rgb_image: Image.Image) -> dict[str, Any]:
    """Heuristic check indicating whether an image resembles a color retinal fundus photo.

    Does NOT block uploads automatically — instead flags warnings for clinician review.
    """
    arr = np.asarray(rgb_image, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    gray = 0.299 * r + 0.587 * g + 0.114 * b

    foreground = gray > 15.0
    fg_ratio = float(foreground.mean())
    if fg_ratio < 0.05:
        return {
            "status": "unlikely_fundus",
            "is_likely_fundus": False,
            "red_to_blue_ratio": 0.0,
            "color_channel_spread": 0.0,
            "warning": "Image is nearly blank or completely black; verify a retinal fundus image was uploaded.",
        }

    fg_r = float(r[foreground].mean())
    fg_g = float(g[foreground].mean())
    fg_b = float(b[foreground].mean())
    red_to_blue = fg_r / max(fg_b, 1.0)
    spread = float(np.std([fg_r, fg_g, fg_b]))

    # Standard color fundus images are warm-toned (R > B) with clear channel separation.
    if spread < 4.0:
        return {
            "status": "uncertain",
            "is_likely_fundus": False,
            "red_to_blue_ratio": round(red_to_blue, 2),
            "color_channel_spread": round(spread, 2),
            "warning": "Image appears nearly grayscale or monochromatic; confirm it is a color retinal fundus photograph.",
        }
    if red_to_blue < 0.85:
        return {
            "status": "unlikely_fundus",
            "is_likely_fundus": False,
            "red_to_blue_ratio": round(red_to_blue, 2),
            "color_channel_spread": round(spread, 2),
            "warning": "Color distribution does not resemble a typical retinal fundus photograph (blue/cool tone dominant).",
        }
    return {
        "status": "likely_fundus",
        "is_likely_fundus": True,
        "red_to_blue_ratio": round(red_to_blue, 2),
        "color_channel_spread": round(spread, 2),
        "warning": None,
    }
