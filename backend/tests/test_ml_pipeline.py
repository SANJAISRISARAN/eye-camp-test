"""Tests for the migrated PyTorch ML inference and preprocessing pipeline."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from ml.inference.classes import CLASS_NAMES, NUM_CLASSES
from ml.inference.model_loader import ModelNotAvailableError
from ml.inference.predictor import DRPredictor
from ml.preprocessing.image_validator import load_and_validate_image
from ml.preprocessing.quality import compute_fundus_quality_metrics
from ml.preprocessing.transforms import preprocess_for_inference

CHECKPOINT_PATH = (
    Path(__file__).resolve().parents[1] / "ml" / "checkpoints" / "original_resnet50_final.pth"
)


def test_class_mapping_exact():
    assert NUM_CLASSES == 5
    assert CLASS_NAMES == {
        0: "No DR",
        1: "Mild NPDR",
        2: "Moderate NPDR",
        3: "Severe NPDR",
        4: "Proliferative DR",
    }


def test_missing_checkpoint_handled_gracefully(tmp_path: Path):
    predictor = DRPredictor(model_path=tmp_path / "does_not_exist.pth")
    assert predictor.load() is False
    assert predictor.is_loaded is False
    assert predictor.status()["loaded"] is False
    with pytest.raises(ModelNotAvailableError):
        predictor.predict(Image.new("RGB", (224, 224), (10, 20, 30)))


@pytest.mark.parametrize(
    "mode,fmt",
    [
        ("RGB", "PNG"),
        ("RGBA", "PNG"),
        ("L", "PNG"),
        ("CMYK", "JPEG"),
        ("P", "PNG"),
    ],
)
def test_image_validation_converts_to_rgb(mode: str, fmt: str):
    color = (120, 60, 30, 128) if mode == "RGBA" else (0, 50, 100, 10) if mode == "CMYK" else 100 if mode in ("L", "P") else (120, 60, 30)
    buf = io.BytesIO()
    Image.new(mode, (300, 260), color).save(buf, format=fmt)
    rgb, meta = load_and_validate_image(buf.getvalue(), filename=f"test.{fmt.lower()}")
    assert rgb.mode == "RGB"
    assert meta["width"] == 300 and meta["height"] == 260


def test_invalid_and_empty_uploads_rejected():
    with pytest.raises(ValueError):
        load_and_validate_image(b"", filename="empty.png")
    with pytest.raises(ValueError):
        load_and_validate_image(b"not an image", filename="bad.jpg")


def test_transform_shape_and_quality_metrics():
    img = Image.new("RGB", (400, 320), (80, 40, 20))
    tensor = preprocess_for_inference(img)
    assert tuple(tensor.shape) == (1, 3, 224, 224)
    quality = compute_fundus_quality_metrics(img)
    assert "mean_brightness" in quality
    assert "contrast_std" in quality
    assert quality["status"] in ("acceptable", "warning", "unsuitable")


@pytest.mark.skipif(not CHECKPOINT_PATH.is_file(), reason="Checkpoint file not present.")
def test_real_checkpoint_inference():
    predictor = DRPredictor(
        model_path=CHECKPOINT_PATH,
        device_preference="cpu",
        model_version="resnet50-original-v1",
    )
    assert predictor.load() is True
    assert predictor.is_loaded is True
    assert predictor.model is not None
    assert predictor.model.training is False  # Confirmed eval mode

    status = predictor.status()
    assert status["model_filename"] == "original_resnet50_final.pth"
    assert status["state_dict_keys"] == 320

    arr = np.full((256, 256, 3), (90, 45, 25), dtype=np.uint8)
    result = predictor.predict(Image.fromarray(arr, mode="RGB"))
    assert 0 <= result["predicted_class"] <= 4
    assert len(result["all_classes"]) == 5
    probs = [c["probability"] for c in result["all_classes"]]
    assert all(np.isfinite(p) and 0.0 <= p <= 1.0 for p in probs)
    assert abs(sum(probs) - 1.0) < 1e-3
    assert result["predicted_class"] == int(np.argmax(probs))
    assert result["model_version"] == "resnet50-original-v1"
    assert "not a confirmed medical diagnosis" in result["disclaimer"].lower()
