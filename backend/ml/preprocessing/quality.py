"""Retinal fundus image quality assessment with 3-tier clinical grading.

Quality statuses:
- `acceptable`: Adequate resolution, sharpness, illumination, contrast, and retinal FOV.
- `warning`: One or more quality concerns detected; clinician review advised.
- `unsuitable`: Severe quality or fundus-validity issues; re-imaging strongly recommended.

NOTE: Predictions are NEVER suppressed based on quality status.
The default thresholds in `QualityThresholds` are initial engineering heuristics and
must be calibrated on your representative APTOS 2019 validation split using
`backend/ml/evaluation/benchmark_pipeline.py` before production sign-off.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

from .fundus_processing import detect_retinal_fov_mask
from .image_validator import assess_fundus_validity

try:
    import cv2  # type: ignore

    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False


@dataclass(frozen=True)
class QualityThresholds:
    """Configurable initial heuristic thresholds (calibrate on APTOS validation split)."""

    min_warn_resolution: int = 224
    min_unsuitable_resolution: int = 128

    fov_warn_min_pct: float = 25.0
    fov_unsuitable_min_pct: float = 10.0

    brightness_warn_low: float = 35.0
    brightness_unsuitable_low: float = 18.0
    brightness_warn_high: float = 205.0
    brightness_unsuitable_high: float = 235.0

    contrast_warn_low: float = 18.0
    contrast_unsuitable_low: float = 8.0

    underexposed_warn_pct: float = 35.0
    underexposed_unsuitable_pct: float = 70.0
    overexposed_warn_pct: float = 15.0
    overexposed_unsuitable_pct: float = 40.0

    sharpness_warn_low: float = 25.0
    sharpness_unsuitable_low: float = 8.0


DEFAULT_THRESHOLDS = QualityThresholds()


def compute_fundus_quality_metrics(
    rgb_image: Image.Image,
    thresholds: QualityThresholds = DEFAULT_THRESHOLDS,
) -> dict[str, Any]:
    """Evaluate blur, brightness, contrast, exposure, FOV visibility, and fundus validity."""
    arr = np.asarray(rgb_image.convert("RGB"), dtype=np.uint8)
    height, width = arr.shape[:2]

    gray_f32 = (
        0.299 * arr[:, :, 0].astype(np.float32)
        + 0.587 * arr[:, :, 1].astype(np.float32)
        + 0.114 * arr[:, :, 2].astype(np.float32)
    )

    fov_mask, fov_ratio, fov_bbox = detect_retinal_fov_mask(arr)
    fov_pct = fov_ratio * 100.0
    use_mask = fov_mask if fov_mask.any() else np.ones((height, width), dtype=bool)
    roi_gray = gray_f32[use_mask]

    mean_brightness = float(roi_gray.mean())
    std_contrast = float(roi_gray.std())
    dark_ratio = float((gray_f32 < 15.0).mean())
    underexposed_pct = float((roi_gray < 20.0).mean()) * 100.0
    overexposed_pct = float((roi_gray > 240.0).mean()) * 100.0

    # Compute Laplacian variance strictly inside the retinal FOV when OpenCV is available
    laplacian_var: float | None = None
    if _HAS_CV2:
        gray_u8 = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        lap = cv2.Laplacian(gray_u8, cv2.CV_64F)
        lap_roi = lap[use_mask]
        laplacian_var = float(lap_roi.var()) if lap_roi.size > 0 else float(lap.var())

    fundus_check = assess_fundus_validity(rgb_image)

    warnings: list[str] = []
    severe_flags = 0
    warn_flags = 0

    def flag(message: str, severe: bool = False) -> None:
        nonlocal severe_flags, warn_flags
        warnings.append(message)
        if severe:
            severe_flags += 1
        else:
            warn_flags += 1

    # Resolution
    min_side = min(width, height)
    if min_side < thresholds.min_unsuitable_resolution:
        flag(
            f"Very low resolution ({width}x{height}); retinal microaneurysms may not be visible.",
            severe=True,
        )
    elif min_side < thresholds.min_warn_resolution:
        flag(
            f"Low resolution ({width}x{height}); upscaling to 224x224 may soften fine lesions."
        )

    # FOV visibility
    if fov_pct < thresholds.fov_unsuitable_min_pct:
        flag(
            f"Minimal retinal field of view visible ({fov_pct:.1f}% of frame).",
            severe=True,
        )
    elif fov_pct < thresholds.fov_warn_min_pct:
        flag(
            f"Small retinal field of view ({fov_pct:.1f}% of frame); verify proper framing."
        )

    # Brightness & Exposure inside FOV
    if mean_brightness < thresholds.brightness_unsuitable_low:
        flag("Image is severely underexposed / dark inside retinal region.", severe=True)
    elif mean_brightness < thresholds.brightness_warn_low:
        flag("Image appears dark inside retinal region; check illumination.")
    elif mean_brightness > thresholds.brightness_unsuitable_high:
        flag("Image is severely overexposed / washed out.", severe=True)
    elif mean_brightness > thresholds.brightness_warn_high:
        flag("Image appears overexposed or overly bright.")

    if underexposed_pct >= thresholds.underexposed_unsuitable_pct:
        flag(f"Large dark/underexposed retinal area ({underexposed_pct:.1f}%).", severe=True)
    elif underexposed_pct >= thresholds.underexposed_warn_pct:
        flag(f"Moderate underexposure detected ({underexposed_pct:.1f}% dark pixels in FOV).")

    if overexposed_pct >= thresholds.overexposed_unsuitable_pct:
        flag(f"Severe highlight clipping/glare ({overexposed_pct:.1f}%).", severe=True)
    elif overexposed_pct >= thresholds.overexposed_warn_pct:
        flag(f"Glare or overexposed regions detected ({overexposed_pct:.1f}% in FOV).")

    # Contrast inside FOV
    if std_contrast < thresholds.contrast_unsuitable_low:
        flag("Extremely low retinal contrast; anatomical detail may be lost.", severe=True)
    elif std_contrast < thresholds.contrast_warn_low:
        flag("Low contrast detected; verify illumination and focus.")

    # Blur / sharpness inside FOV
    if laplacian_var is not None:
        if laplacian_var < thresholds.sharpness_unsuitable_low:
            flag(
                f"Severe blur detected inside retinal region (sharpness {laplacian_var:.1f}).",
                severe=True,
            )
        elif laplacian_var < thresholds.sharpness_warn_low:
            flag(
                f"Image may be slightly out of focus (sharpness {laplacian_var:.1f})."
            )

    # Fundus photograph validity warning
    if fundus_check["warning"]:
        flag(
            fundus_check["warning"],
            severe=(fundus_check["status"] == "unlikely_fundus"),
        )

    if severe_flags > 0:
        quality_status = "unsuitable"
    elif warn_flags > 0:
        quality_status = "warning"
    else:
        quality_status = "acceptable"

    return {
        "width": width,
        "height": height,
        "mean_brightness": round(mean_brightness, 2),
        "contrast_std": round(std_contrast, 2),
        "dark_pixel_pct": round(dark_ratio * 100.0, 2),
        "fov_coverage_pct": round(fov_pct, 2),
        "fov_bbox": list(fov_bbox) if fov_bbox else None,
        "underexposed_pct": round(underexposed_pct, 2),
        "overexposed_pct": round(overexposed_pct, 2),
        "sharpness_score": round(laplacian_var, 2) if laplacian_var is not None else None,
        "fundus_validity": fundus_check["status"],
        "is_likely_fundus": fundus_check["is_likely_fundus"],
        "status": quality_status,
        "notes": warnings,
        "thresholds_note": (
            "Heuristic default thresholds; calibrate on APTOS 2019 validation split before production sign-off."
        ),
    }
