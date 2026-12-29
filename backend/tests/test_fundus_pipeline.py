"""Tests for enhanced fundus validation, 3-tier quality grading, FOV cropping, and CLAHE."""

from __future__ import annotations

import io
import numpy as np
import pytest
from PIL import Image, ImageDraw

from ml.evaluation.benchmark_pipeline import compute_metrics, quadratic_weighted_kappa
from ml.preprocessing.fundus_processing import (
    apply_clahe_lab,
    crop_fundus_conservative,
    detect_retinal_fov_mask,
    encode_preview_data_url,
    run_fundus_pipeline,
)
from ml.preprocessing.image_validator import assess_fundus_validity, load_and_validate_image
from ml.preprocessing.quality import compute_fundus_quality_metrics


def _synthetic_fundus(size=(512, 512), radius=190, add_texture=True) -> Image.Image:
    """Create a synthetic warm-toned circular fundus-like test image with black borders."""
    img = Image.new("RGB", size, (0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size[0] // 2, size[1] // 2
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=(165, 82, 42))
    if add_texture:
        # Add optic-disc-like bright spot & vessel-like lines for contrast/sharpness
        draw.ellipse([cx + 40, cy - 30, cx + 92, cy + 22], fill=(225, 195, 140))
        for ang in (-0.8, -0.3, 0.25, 0.75):
            x2 = int(cx + np.cos(ang) * radius * 0.8)
            y2 = int(cy + np.sin(ang) * radius * 0.8)
            draw.line([(cx + 66, cy - 4), (x2, y2)], fill=(95, 28, 18), width=3)
    return img


def test_minimum_resolution_rejected():
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (120, 60, 30)).save(buf, format="PNG")
    with pytest.raises(ValueError, match="too small"):
        load_and_validate_image(buf.getvalue(), filename="tiny.png", min_dimension=128)


def test_fundus_validity_flags_blank_and_blue_images():
    blank = Image.new("RGB", (256, 256), (0, 0, 0))
    assert assess_fundus_validity(blank)["status"] == "unlikely_fundus"

    gray_like = Image.new("RGB", (256, 256), (120, 120, 120))
    assert assess_fundus_validity(gray_like)["status"] == "uncertain"

    blue_dom = Image.new("RGB", (256, 256), (20, 60, 200))
    assert assess_fundus_validity(blue_dom)["status"] == "unlikely_fundus"

    fundus = _synthetic_fundus()
    assert assess_fundus_validity(fundus)["is_likely_fundus"] is True


def test_three_tier_quality_metrics():
    # Dark blank image -> unsuitable
    blank_q = compute_fundus_quality_metrics(Image.new("RGB", (300, 300), (0, 0, 0)))
    assert blank_q["status"] == "unsuitable"
    assert len(blank_q["notes"]) > 0

    # Synthetic textured warm fundus -> includes FOV & exposure metrics
    fundus_q = compute_fundus_quality_metrics(_synthetic_fundus())
    assert fundus_q["status"] in ("acceptable", "warning")
    assert fundus_q["fov_coverage_pct"] > 30.0
    assert fundus_q["sharpness_score"] is not None
    assert "underexposed_pct" in fundus_q
    assert "overexposed_pct" in fundus_q


def test_conservative_crop_preserves_aspect_and_original():
    # Wide canvas with big black sidebars around a circular fundus
    orig = _synthetic_fundus(size=(800, 500), radius=190)
    orig_bytes = orig.tobytes()
    cropped, info = crop_fundus_conservative(orig, pad_ratio=0.04)
    assert info["crop_applied"] is True
    assert info["aspect_preserved"] is True
    assert cropped.size[0] == cropped.size[1]  # square-padded
    assert orig.tobytes() == orig_bytes  # original unmodified


def test_clahe_lab_and_pipeline_timing():
    orig = _synthetic_fundus()
    enhanced, applied = apply_clahe_lab(orig, clip_limit=1.5, tile_grid_size=8)
    assert applied is True
    assert enhanced.size == orig.size
    assert enhanced.mode == "RGB"

    processed, info = run_fundus_pipeline(
        orig,
        enable_crop=True,
        enable_clahe=True,
        clahe_clip_limit=1.5,
    )
    assert info["clahe_applied"] is True
    assert info["preprocessing_time_ms"] >= 0.0
    data_url = encode_preview_data_url(processed)
    assert data_url.startswith("data:image/jpeg;base64,")


def test_fov_mask_detects_region():
    arr = np.asarray(_synthetic_fundus(), dtype=np.uint8)
    mask, ratio, bbox = detect_retinal_fov_mask(arr)
    assert mask.shape == arr.shape[:2]
    assert 0.3 < ratio < 0.7
    assert bbox is not None


def test_benchmark_metrics_and_qwk():
    y_true = [0, 1, 2, 3, 4, 0, 2, 4]
    y_pred = [0, 1, 2, 3, 4, 0, 2, 3]
    qwk = quadratic_weighted_kappa(np.array(y_true), np.array(y_pred))
    assert 0.9 < qwk <= 1.0
    m = compute_metrics(y_true, y_pred)
    assert "focus_recall" in m
    assert "grade_1_mild_npdr" in m["focus_recall"]
    assert "grade_3_severe_npdr" in m["focus_recall"]
    assert "grade_4_proliferative_dr" in m["focus_recall"]
