"""Conservative retinal fundus region detection, aspect-preserving crop, and LAB CLAHE.

Safety design goals:
- Never mutate the original uploaded PIL image.
- Use conservative padding so peripheral retinal structures/lesions are not clipped.
- Preserve aspect ratio via black square padding before Resize((224, 224)).
- Apply optional CLAHE only to the CIE LAB lightness (L) channel so retinal hue is preserved.
- Enhancement is OFF by default until validated against the APTOS 2019 validation split.
"""

from __future__ import annotations

import base64
import io
import time
from typing import Any

import numpy as np
from PIL import Image

try:
    import cv2  # type: ignore

    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False


def detect_retinal_fov_mask(
    rgb_array: np.ndarray,
    intensity_threshold: int = 12,
) -> tuple[np.ndarray, float, tuple[int, int, int, int] | None]:
    """Detect the retinal field-of-view (FOV) mask conservatively.

    Returns:
        (mask_bool, coverage_ratio, bbox_xywh_or_none)
    """
    h, w = rgb_array.shape[:2]
    gray = (
        0.299 * rgb_array[:, :, 0].astype(np.float32)
        + 0.587 * rgb_array[:, :, 1].astype(np.float32)
        + 0.114 * rgb_array[:, :, 2].astype(np.float32)
    )
    raw_mask = (gray > intensity_threshold).astype(np.uint8)

    if _HAS_CV2:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        cleaned = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)

        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(cleaned, connectivity=8)
        if num_labels > 1:
            # Ignore background label 0; pick the largest foreground component
            largest_idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            area = int(stats[largest_idx, cv2.CC_STAT_AREA])
            if area > 0:
                mask = labels == largest_idx
                x = int(stats[largest_idx, cv2.CC_STAT_LEFT])
                y = int(stats[largest_idx, cv2.CC_STAT_TOP])
                bw = int(stats[largest_idx, cv2.CC_STAT_WIDTH])
                bh = int(stats[largest_idx, cv2.CC_STAT_HEIGHT])
                return mask, float(area) / float(h * w), (x, y, bw, bh)

    # Pure-NumPy fallback
    ys, xs = np.where(raw_mask > 0)
    if ys.size == 0 or xs.size == 0:
        return np.zeros((h, w), dtype=bool), 0.0, None

    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    mask = raw_mask > 0
    return mask, float(mask.sum()) / float(h * w), (x0, y0, x1 - x0, y1 - y0)


def crop_fundus_conservative(
    rgb_image: Image.Image,
    pad_ratio: float = 0.04,
    intensity_threshold: int = 12,
    min_trim_ratio: float = 0.06,
) -> tuple[Image.Image, dict[str, Any]]:
    """Conservatively crop black borders around the retina while preserving aspect ratio.

    Skips cropping when:
    - No valid retinal region is detected.
    - Bounding box already fills almost the entire frame (no meaningful borders to trim).
    - Detected region is suspiciously tiny (< 10% of image area) to avoid cutting anatomy.
    """
    arr = np.asarray(rgb_image.convert("RGB"), dtype=np.uint8)
    h, w = arr.shape[:2]
    _, coverage, bbox = detect_retinal_fov_mask(arr, intensity_threshold=intensity_threshold)

    if bbox is None or coverage < 0.10:
        return rgb_image.copy(), {
            "crop_applied": False,
            "reason": "no_clear_fundus_region",
            "fov_coverage_pct": round(coverage * 100.0, 2),
            "crop_box": None,
            "aspect_preserved": True,
        }

    x, y, bw, bh = bbox
    trim_fraction_w = 1.0 - (bw / float(w))
    trim_fraction_h = 1.0 - (bh / float(h))
    if trim_fraction_w < min_trim_ratio and trim_fraction_h < min_trim_ratio:
        return rgb_image.copy(), {
            "crop_applied": False,
            "reason": "minimal_borders",
            "fov_coverage_pct": round(coverage * 100.0, 2),
            "crop_box": [x, y, bw, bh],
            "aspect_preserved": True,
        }

    # Add generous symmetric padding so peripheral retina is never clipped
    pad_x = int(round(bw * pad_ratio))
    pad_y = int(round(bh * pad_ratio))
    x0 = max(0, x - pad_x)
    y0 = max(0, y - pad_y)
    x1 = min(w, x + bw + pad_x)
    y1 = min(h, y + bh + pad_y)

    cropped = arr[y0:y1, x0:x1]
    ch, cw = cropped.shape[:2]

    # Preserve aspect ratio with centered black square padding
    side = max(ch, cw)
    canvas = np.zeros((side, side, 3), dtype=np.uint8)
    off_y = (side - ch) // 2
    off_x = (side - cw) // 2
    canvas[off_y : off_y + ch, off_x : off_x + cw] = cropped

    return Image.fromarray(canvas, mode="RGB"), {
        "crop_applied": True,
        "reason": "cropped_and_square_padded",
        "fov_coverage_pct": round(coverage * 100.0, 2),
        "crop_box": [x0, y0, x1 - x0, y1 - y0],
        "aspect_preserved": True,
    }


def apply_clahe_lab(
    rgb_image: Image.Image,
    clip_limit: float = 1.5,
    tile_grid_size: int = 8,
) -> tuple[Image.Image, bool]:
    """Apply conservative CLAHE solely to the CIE LAB lightness (L) channel.

    Preserves color channels (a, b) to avoid distorting hemorrhage/exudate colors.
    Returns (enhanced_image, applied_flag).
    """
    if not _HAS_CV2:
        return rgb_image.copy(), False

    safe_clip = float(max(0.5, min(clip_limit, 4.0)))
    safe_grid = int(max(4, min(tile_grid_size, 16)))

    arr = np.asarray(rgb_image.convert("RGB"), dtype=np.uint8)
    lab = cv2.cvtColor(arr, cv2.COLOR_RGB2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)

    clahe = cv2.createCLAHE(clipLimit=safe_clip, tileGridSize=(safe_grid, safe_grid))
    l_enhanced = clahe.apply(l_chan)

    merged = cv2.merge((l_enhanced, a_chan, b_chan))
    rgb_out = cv2.cvtColor(merged, cv2.COLOR_LAB2RGB)
    return Image.fromarray(rgb_out, mode="RGB"), True


def run_fundus_pipeline(
    rgb_image: Image.Image,
    *,
    enable_crop: bool = False,
    enable_clahe: bool = False,
    clahe_clip_limit: float = 1.5,
    clahe_tile_grid_size: int = 8,
) -> tuple[Image.Image, dict[str, Any]]:
    """Run the configurable fundus preprocessing pipeline without mutating input."""
    t0 = time.perf_counter()
    orig_w, orig_h = rgb_image.size
    current = rgb_image.copy()

    crop_info: dict[str, Any] = {
        "crop_applied": False,
        "reason": "disabled",
        "crop_box": None,
        "aspect_preserved": True,
    }
    if enable_crop:
        current, crop_info = crop_fundus_conservative(current)

    clahe_applied = False
    if enable_clahe:
        current, clahe_applied = apply_clahe_lab(
            current,
            clip_limit=clahe_clip_limit,
            tile_grid_size=clahe_tile_grid_size,
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    proc_w, proc_h = current.size

    return current, {
        "enable_crop_requested": enable_crop,
        "crop_applied": bool(crop_info.get("crop_applied", False)),
        "crop_reason": crop_info.get("reason", "disabled"),
        "crop_box": crop_info.get("crop_box"),
        "aspect_preserved": bool(crop_info.get("aspect_preserved", True)),
        "enable_clahe_requested": enable_clahe,
        "clahe_applied": clahe_applied,
        "clahe_clip_limit": clahe_clip_limit if clahe_applied else None,
        "clahe_tile_grid_size": clahe_tile_grid_size if clahe_applied else None,
        "original_dimensions": f"{orig_w}x{orig_h}",
        "processed_dimensions": f"{proc_w}x{proc_h}",
        "preprocessing_time_ms": round(elapsed_ms, 2),
    }


def encode_preview_data_url(rgb_image: Image.Image, max_side: int = 512, quality: int = 86) -> str:
    """Encode a resized JPEG data URL for side-by-side comparison in the UI."""
    preview = rgb_image.copy()
    preview.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    preview.save(buf, format="JPEG", quality=quality)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"
