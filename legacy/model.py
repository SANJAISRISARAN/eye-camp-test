"""Model loading, image preprocessing, and inference utilities for
the Diabetic Retinopathy Detection System (ResNet50, 5 classes).
"""

from __future__ import annotations

import io
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Union

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageOps, UnidentifiedImageError
from torchvision import models, transforms

# ---------------------------------------------------------------------------
# Project paths & constants
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "original_resnet50_final.pth"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
REPORTS_DIR = OUTPUTS_DIR / "reports"
EVALUATION_DIR = OUTPUTS_DIR / "evaluation"

NUM_CLASSES = 5
IMAGE_SIZE = (224, 224)
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

# Exact class mapping required by the trained checkpoint
CLASS_NAMES: dict[int, str] = {
    0: "No DR",
    1: "Mild Diabetic Retinopathy",
    2: "Moderate Diabetic Retinopathy",
    3: "Severe Diabetic Retinopathy",
    4: "Proliferative Diabetic Retinopathy",
}

CLASS_METADATA: dict[int, dict[str, str]] = {
    0: {
        "id": "0",
        "name": "No DR",
        "short_name": "No DR",
        "severity": "No Apparent Retinopathy",
        "urgency": "Routine",
        "color": "#059669",
        "bg_color": "#ECFDF5",
        "border_color": "#A7F3D0",
        "summary": (
            "No visible signs of diabetic retinopathy were detected by the model "
            "in this retinal fundus image."
        ),
        "recommendation": (
            "Continue routine annual dilated eye examinations and maintain "
            "healthy glycemic, blood pressure, and lipid control as advised by "
            "your eye care professional."
        ),
        "findings": "Normal retinal appearance without detectable microaneurysms, hemorrhages, or exudates.",
    },
    1: {
        "id": "1",
        "name": "Mild Diabetic Retinopathy",
        "short_name": "Mild DR",
        "severity": "Mild Non-Proliferative (NPDR)",
        "urgency": "Low–Moderate",
        "color": "#CA8A04",
        "bg_color": "#FEFCE8",
        "border_color": "#FDE047",
        "summary": (
            "Features consistent with early, mild diabetic retinopathy were "
            "detected. Monitoring helps prevent progression."
        ),
        "recommendation": (
            "Schedule a comprehensive dilated eye exam with an ophthalmologist "
            "or optometrist within the next 6–12 months and review diabetes management."
        ),
        "findings": "Microaneurysms only (tiny focal dilations of retinal capillaries).",
    },
    2: {
        "id": "2",
        "name": "Moderate Diabetic Retinopathy",
        "short_name": "Moderate DR",
        "severity": "Moderate Non-Proliferative (NPDR)",
        "urgency": "Moderate",
        "color": "#EA580C",
        "bg_color": "#FFF7ED",
        "border_color": "#FDBA74",
        "summary": (
            "Signs consistent with moderate diabetic retinopathy were detected. "
            "Clinical evaluation is recommended to confirm the stage and check for macular edema."
        ),
        "recommendation": (
            "Arrange an ophthalmology consultation within 3–6 months for a detailed "
            "clinical examination and potential retinal imaging (such as OCT)."
        ),
        "findings": "More than microaneurysms alone, including scattered hemorrhages, hard exudates, or cotton-wool spots, but less than severe NPDR.",
    },
    3: {
        "id": "3",
        "name": "Severe Diabetic Retinopathy",
        "short_name": "Severe DR",
        "severity": "Severe Non-Proliferative (NPDR)",
        "urgency": "High",
        "color": "#DC2626",
        "bg_color": "#FEF2F2",
        "border_color": "#FCA5A5",
        "summary": (
            "Features consistent with severe non-proliferative diabetic retinopathy "
            "were detected, indicating elevated risk of progression to proliferative disease."
        ),
        "recommendation": (
            "Seek prompt evaluation by a retina specialist / ophthalmologist "
            "(typically within 2–4 weeks) for confirmation and close monitoring or treatment planning."
        ),
        "findings": "Extensive intraretinal hemorrhages, venous beading, and/or prominent intraretinal microvascular abnormalities (IRMA).",
    },
    4: {
        "id": "4",
        "name": "Proliferative Diabetic Retinopathy",
        "short_name": "Proliferative DR",
        "severity": "Proliferative (PDR)",
        "urgency": "Urgent",
        "color": "#991B1B",
        "bg_color": "#FEF2F2",
        "border_color": "#F87171",
        "summary": (
            "Features consistent with advanced, proliferative diabetic retinopathy "
            "were detected. Timely specialist assessment is strongly advised."
        ),
        "recommendation": (
            "Seek urgent assessment by a retina specialist / ophthalmologist as soon "
            "as possible to verify findings and discuss vision-preserving interventions."
        ),
        "findings": "Neovascularization (abnormal fragile blood vessel growth), vitreous/preretinal hemorrhage, or fibrous proliferation.",
    },
}

# Exact preprocessing pipeline specified for the trained checkpoint
PREPROCESS_TRANSFORM = transforms.Compose(
    [
        transforms.Resize(IMAGE_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=IMAGENET_MEAN,
            std=IMAGENET_STD,
        ),
    ]
)


# ---------------------------------------------------------------------------
# Model construction & loading
# ---------------------------------------------------------------------------

def get_device() -> torch.device:
    """Select CUDA if available, otherwise fall back to CPU."""
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def build_model() -> nn.Module:
    """Construct the exact ResNet50 architecture matching the trained checkpoint."""
    model = models.resnet50(weights=None)
    model.fc = nn.Sequential(
        nn.Dropout(p=0.5),
        nn.Linear(2048, NUM_CLASSES),
    )
    return model


def load_model(
    model_path: Union[str, Path] = DEFAULT_MODEL_PATH,
    device: torch.device | None = None,
) -> tuple[nn.Module, torch.device, dict[str, Any]]:
    """Load and verify the trained ResNet50 checkpoint.

    Returns:
        (model, device, metadata)
    """
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found at: {path}. "
            "Ensure 'models/original_resnet50_final.pth' is present."
        )

    if device is None:
        device = get_device()

    model = build_model()

    checkpoint = torch.load(
        path,
        map_location=device,
        weights_only=True,
    )

    if not isinstance(checkpoint, dict):
        raise ValueError(
            f"Unexpected checkpoint format: expected state_dict mapping, got {type(checkpoint).__name__}."
        )

    model.load_state_dict(checkpoint)
    model.to(device)
    model.eval()

    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    file_size_mb = path.stat().st_size / (1024 * 1024)

    metadata: dict[str, Any] = {
        "model_path": str(path),
        "model_filename": path.name,
        "architecture": "ResNet50",
        "classifier_head": "Sequential(Dropout(p=0.5), Linear(2048, 5))",
        "num_classes": NUM_CLASSES,
        "state_dict_keys": len(checkpoint),
        "total_parameters": total_params,
        "trainable_parameters": trainable_params,
        "file_size_mb": round(file_size_mb, 2),
        "device": str(device).upper(),
        "torch_version": torch.__version__,
        "input_size": f"{IMAGE_SIZE[0]}×{IMAGE_SIZE[1]} RGB",
        "loaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return model, device, metadata


# ---------------------------------------------------------------------------
# Image validation, RGB conversion & preprocessing
# ---------------------------------------------------------------------------

def _convert_to_rgb(image: Image.Image) -> Image.Image:
    """Convert any PIL image mode cleanly into an 8-bit RGB image.

    For images containing an alpha channel, composites onto a black background
    so transparent borders behave like standard fundus image padding.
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


def _compute_quality_metrics(rgb_image: Image.Image) -> dict[str, Any]:
    """Compute lightweight brightness, contrast, and framing checks."""
    arr = np.asarray(rgb_image, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    mean_brightness = float(gray.mean())
    std_contrast = float(gray.std())
    dark_ratio = float((gray < 15.0).mean())
    width, height = rgb_image.size

    notes: list[str] = []
    if min(width, height) < 224:
        notes.append("Low resolution (< 224 px on shortest side); upscaling may soften fine retinal lesions.")
    if mean_brightness < 25:
        notes.append("Image appears unusually dark; ensure proper fundus illumination.")
    elif mean_brightness > 215:
        notes.append("Image appears overexposed / very bright.")
    if std_contrast < 18:
        notes.append("Low contrast detected; verify the upload is a retinal fundus photograph.")

    return {
        "mean_brightness": round(mean_brightness, 1),
        "contrast_std": round(std_contrast, 1),
        "dark_pixel_pct": round(dark_ratio * 100.0, 1),
        "status": "Review Recommended" if notes else "Good",
        "notes": notes,
    }


def load_and_validate_image(
    source: Union[bytes, str, Path, BinaryIO, Image.Image],
    filename: str | None = None,
) -> tuple[Image.Image, dict[str, Any]]:
    """Safely open, validate, and convert an uploaded image to RGB.

    Raises:
        ValueError: With a user-friendly message when the file is invalid or corrupt.
    """
    file_size_bytes: int | None = None
    inferred_name = filename or "uploaded_image"

    try:
        if isinstance(source, Image.Image):
            raw_img = source.copy()
            img_format = raw_img.format or "IMAGE"
        elif isinstance(source, (str, Path)):
            p = Path(source)
            inferred_name = filename or p.name
            if not p.exists():
                raise ValueError(f"File not found: {p.name}")
            file_size_bytes = p.stat().st_size
            raw_bytes = p.read_bytes()
            if not raw_bytes:
                raise ValueError(f"'{inferred_name}' is empty.")
            raw_img = Image.open(io.BytesIO(raw_bytes))
            raw_img.load()
            img_format = raw_img.format or p.suffix.lstrip(".").upper()
        else:
            if isinstance(source, bytes):
                raw_bytes = source
            else:
                if hasattr(source, "seek"):
                    source.seek(0)
                raw_bytes = source.read()
                if hasattr(source, "name") and filename is None:
                    inferred_name = str(source.name)

            if not raw_bytes:
                raise ValueError(f"'{inferred_name}' is empty (0 bytes).")

            file_size_bytes = len(raw_bytes)
            raw_img = Image.open(io.BytesIO(raw_bytes))
            raw_img.load()
            img_format = raw_img.format or "UNKNOWN"
    except UnidentifiedImageError as exc:
        raise ValueError(
            f"'{inferred_name}' is not a valid or supported image file. "
            "Please upload a JPG, PNG, BMP, TIFF, or WebP retinal fundus image."
        ) from exc
    except OSError as exc:
        raise ValueError(
            f"'{inferred_name}' appears to be corrupted or truncated and could not be decoded."
        ) from exc

    original_mode = raw_img.mode
    raw_img = ImageOps.exif_transpose(raw_img)
    width, height = raw_img.size

    if width <= 0 or height <= 0:
        raise ValueError(f"'{inferred_name}' has invalid dimensions ({width}×{height}).")

    rgb_image = _convert_to_rgb(raw_img)
    quality = _compute_quality_metrics(rgb_image)

    info: dict[str, Any] = {
        "filename": inferred_name,
        "format": img_format,
        "original_mode": original_mode,
        "converted_mode": rgb_image.mode,
        "width": width,
        "height": height,
        "dimensions": f"{width} × {height} px",
        "file_size_kb": round(file_size_bytes / 1024.0, 1) if file_size_bytes is not None else None,
        "quality": quality,
    }
    return rgb_image, info


def preprocess_image(image: Image.Image) -> torch.Tensor:
    """Apply the exact inference transforms and add batch dimension."""
    rgb = _convert_to_rgb(image)
    tensor = PREPROCESS_TRANSFORM(rgb)
    return tensor.unsqueeze(0)


def get_preprocessed_preview(image: Image.Image) -> Image.Image:
    """Return the 224x224 resized RGB image used as input before normalization."""
    rgb = _convert_to_rgb(image)
    return transforms.Resize(IMAGE_SIZE)(rgb)


# ---------------------------------------------------------------------------
# Inference & reporting helpers
# ---------------------------------------------------------------------------

def predict_image(
    model: nn.Module,
    image: Image.Image,
    device: torch.device,
) -> dict[str, Any]:
    """Run forward inference with torch.no_grad() and return softmax probabilities."""
    input_tensor = preprocess_image(image).to(device)

    start_time = time.perf_counter()
    with torch.no_grad():
        logits = model(input_tensor)
        probs_tensor = torch.softmax(logits, dim=1)[0]
    elapsed_ms = (time.perf_counter() - start_time) * 1000.0

    probs = probs_tensor.cpu().numpy().astype(float)
    predicted_class = int(np.argmax(probs))
    confidence = float(probs[predicted_class])

    all_classes: list[dict[str, Any]] = []
    prob_by_name: dict[str, float] = {}
    for idx in range(NUM_CLASSES):
        name = CLASS_NAMES[idx]
        p_val = float(probs[idx])
        prob_by_name[name] = p_val
        meta = CLASS_METADATA[idx]
        all_classes.append(
            {
                "class_id": idx,
                "label": name,
                "display_label": f"{idx} - {name}",
                "short_name": meta["short_name"],
                "severity": meta["severity"],
                "urgency": meta["urgency"],
                "probability": p_val,
                "probability_pct": round(p_val * 100.0, 2),
                "color": meta["color"],
                "is_predicted": idx == predicted_class,
            }
        )

    return {
        "predicted_class": predicted_class,
        "predicted_label": CLASS_NAMES[predicted_class],
        "display_label": f"{predicted_class} - {CLASS_NAMES[predicted_class]}",
        "confidence": confidence,
        "confidence_pct": round(confidence * 100.0, 2),
        "probabilities": prob_by_name,
        "probabilities_array": probs.tolist(),
        "all_classes": all_classes,
        "class_info": CLASS_METADATA[predicted_class],
        "inference_time_ms": round(elapsed_ms, 1),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def build_report_dataframe(
    entries: list[dict[str, Any]],
) -> pd.DataFrame:
    """Convert one or more prediction records into a clean tabular DataFrame."""
    rows: list[dict[str, Any]] = []
    for entry in entries:
        pred = entry["prediction"]
        img_info = entry.get("image_info", {})
        row: dict[str, Any] = {
            "Timestamp": pred["timestamp"],
            "Filename": img_info.get("filename", "image"),
            "Dimensions": img_info.get("dimensions", ""),
            "Original Mode": img_info.get("original_mode", ""),
            "Predicted Class ID": pred["predicted_class"],
            "Predicted Category": pred["predicted_label"],
            "Confidence (%)": round(pred["confidence"] * 100.0, 2),
            "Urgency": pred["class_info"]["urgency"],
            "Inference (ms)": pred["inference_time_ms"],
        }
        for idx in range(NUM_CLASSES):
            c_name = CLASS_NAMES[idx]
            row[f"P({idx}: {c_name}) (%)"] = round(pred["probabilities"][c_name] * 100.0, 2)
        rows.append(row)
    return pd.DataFrame(rows)


def build_text_summary(entry: dict[str, Any], model_meta: dict[str, Any]) -> str:
    """Build a concise plain-text screening summary suitable for download."""
    pred = entry["prediction"]
    info = entry.get("image_info", {})
    meta = pred["class_info"]

    lines = [
        "DIABETIC RETINOPATHY AI SCREENING SUMMARY",
        "=" * 48,
        f"Timestamp          : {pred['timestamp']}",
        f"Image File         : {info.get('filename', 'N/A')}",
        f"Image Dimensions   : {info.get('dimensions', 'N/A')}",
        f"Original Mode      : {info.get('original_mode', 'N/A')} -> RGB",
        "",
        "PREDICTION RESULT",
        "-" * 48,
        f"Predicted Category : {pred['display_label']}",
        f"Severity Level     : {meta['severity']}",
        f"Model Confidence   : {pred['confidence'] * 100:.2f}%",
        f"Screening Urgency  : {meta['urgency']}",
        f"Inference Time     : {pred['inference_time_ms']:.1f} ms",
        "",
        "CLASS PROBABILITIES (SOFTMAX)",
        "-" * 48,
    ]
    for c in pred["all_classes"]:
        marker = "  <-- PREDICTED" if c["is_predicted"] else ""
        lines.append(f"  {c['display_label']:<40} {c['probability'] * 100:6.2f}%{marker}")

    lines.extend(
        [
            "",
            "SCREENING INTERPRETATION",
            "-" * 48,
            meta["summary"],
            "",
            "RECOMMENDED NEXT STEP",
            "-" * 48,
            meta["recommendation"],
            "",
            "MODEL DETAILS",
            "-" * 48,
            f"Checkpoint         : {model_meta.get('model_filename', 'original_resnet50_final.pth')}",
            f"Architecture       : {model_meta.get('architecture', 'ResNet50')} + {model_meta.get('classifier_head', '')}",
            f"Device             : {model_meta.get('device', 'CPU')}",
            "",
            "MEDICAL DISCLAIMER",
            "-" * 48,
            "This output is generated by an AI research/screening model and is NOT a",
            "medical diagnosis. Always consult a qualified ophthalmologist or retina",
            "specialist for clinical evaluation and treatment decisions.",
        ]
    )
    return "\n".join(lines)


def save_report_to_outputs(
    entries: list[dict[str, Any]],
    model_meta: dict[str, Any],
    output_dir: Union[str, Path] = REPORTS_DIR,
    prefix: str = "dr_screening",
) -> tuple[Path, Path]:
    """Persist prediction results as CSV and JSON inside outputs/reports/."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    csv_path = out_path / f"{prefix}_{stamp}.csv"
    json_path = out_path / f"{prefix}_{stamp}.json"

    df = build_report_dataframe(entries)
    df.to_csv(csv_path, index=False)

    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "model": {
            "filename": model_meta.get("model_filename"),
            "architecture": model_meta.get("architecture"),
            "classifier_head": model_meta.get("classifier_head"),
            "device": model_meta.get("device"),
        },
        "disclaimer": (
            "AI-assisted screening output only. Not a clinical diagnosis. "
            "Consult a qualified ophthalmologist."
        ),
        "results": [
            {
                "image_info": e.get("image_info", {}),
                "prediction": {
                    "predicted_class": e["prediction"]["predicted_class"],
                    "predicted_label": e["prediction"]["predicted_label"],
                    "confidence_pct": e["prediction"]["confidence_pct"],
                    "urgency": e["prediction"]["class_info"]["urgency"],
                    "probabilities_pct": {
                        c["display_label"]: c["probability_pct"]
                        for c in e["prediction"]["all_classes"]
                    },
                    "inference_time_ms": e["prediction"]["inference_time_ms"],
                    "timestamp": e["prediction"]["timestamp"],
                },
            }
            for e in entries
        ],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return csv_path, json_path


if __name__ == "__main__":
    print("Verifying Diabetic Retinopathy ResNet50 model...")
    loaded_model, active_device, info = load_model()
    print(f"Checkpoint loaded successfully from: {info['model_path']}")
    print(f"Device            : {info['device']}")
    print(f"Architecture      : {info['architecture']} -> {info['classifier_head']}")
    print(f"State dict keys   : {info['state_dict_keys']}")
    print(f"Parameters        : {info['total_parameters']:,}")
    print(f"File size         : {info['file_size_mb']} MB")

    dummy_img = Image.new("RGB", (512, 512), color=(40, 20, 10))
    res = predict_image(loaded_model, dummy_img, active_device)
    print(f"Smoke test output : {res['display_label']} ({res['confidence_pct']:.2f}%) in {res['inference_time_ms']} ms")
    print(f"Probability sum   : {sum(res['probabilities'].values()):.6f}")
