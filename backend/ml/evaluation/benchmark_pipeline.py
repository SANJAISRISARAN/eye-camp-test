"""Reproducible APTOS 2019 preprocessing benchmark harness.

Compares four preprocessing configurations on IDENTICAL validation/test splits
using the existing trained ResNet50 checkpoint (without retraining):
  1. original                (Resize 224x224 + ImageNet Normalize only)
  2. fundus_crop             (Conservative retinal FOV crop + square pad + Resize + Normalize)
  3. fundus_crop_clahe_1_5   (Crop + LAB CLAHE clip=1.5 + Resize + Normalize)
  4. fundus_crop_clahe_2_0   (Crop + LAB CLAHE clip=2.0 + Resize + Normalize)

Methodology:
  - Select the winning preprocessing configuration on `--split val` ONLY.
  - Evaluate ONCE on the held-out `--split test`. Never tune thresholds on test data.

Example usage:
  python -m ml.evaluation.benchmark_pipeline ^
      --csv path/to/val.csv ^
      --images path/to/val_images ^
      --split val ^
      --output ml/evaluation/benchmark_val.json
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from ..inference.classes import CLASS_NAMES, NUM_CLASSES
from ..inference.predictor import DRPredictor
from ..preprocessing.fundus_processing import run_fundus_pipeline
from ..preprocessing.image_validator import SUPPORTED_EXTENSIONS, load_and_validate_image
from ..preprocessing.quality import compute_fundus_quality_metrics

DEFAULT_CHECKPOINT = Path(__file__).resolve().parents[1] / "checkpoints" / "original_resnet50_final.pth"

EXPERIMENTS: list[dict[str, Any]] = [
    {"name": "original", "enable_crop": False, "enable_clahe": False, "clip_limit": 1.5},
    {"name": "fundus_crop", "enable_crop": True, "enable_clahe": False, "clip_limit": 1.5},
    {"name": "fundus_crop_clahe_1_5", "enable_crop": True, "enable_clahe": True, "clip_limit": 1.5},
    {"name": "fundus_crop_clahe_2_0", "enable_crop": True, "enable_clahe": True, "clip_limit": 2.0},
]


def quadratic_weighted_kappa(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int = NUM_CLASSES) -> float:
    """Compute Quadratic Weighted Kappa (QWK) without requiring scikit-learn."""
    if y_true.size == 0:
        return 0.0
    conf = np.zeros((num_classes, num_classes), dtype=np.float64)
    for t, p in zip(y_true, y_pred):
        conf[int(t), int(p)] += 1.0

    weights = np.zeros((num_classes, num_classes), dtype=np.float64)
    for i in range(num_classes):
        for j in range(num_classes):
            weights[i, j] = ((i - j) ** 2) / float((num_classes - 1) ** 2)

    hist_true = conf.sum(axis=1)
    hist_pred = conf.sum(axis=0)
    expected = np.outer(hist_true, hist_pred) / float(y_true.size)

    denom = float((weights * expected).sum())
    if denom == 0.0:
        return 0.0
    return float(1.0 - (weights * conf).sum() / denom)


def compute_metrics(y_true: list[int], y_pred: list[int]) -> dict[str, Any]:
    yt = np.asarray(y_true, dtype=int)
    yp = np.asarray(y_pred, dtype=int)
    accuracy = float((yt == yp).mean()) if yt.size else 0.0

    per_class: dict[str, dict[str, float]] = {}
    precisions: list[float] = []
    recalls: list[float] = []
    f1s: list[float] = []

    for c in range(NUM_CLASSES):
        tp = int(((yt == c) & (yp == c)).sum())
        fp = int(((yt != c) & (yp == c)).sum())
        fn = int(((yt == c) & (yp != c)).sum())
        support = int((yt == c).sum())

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)
        per_class[f"{c} - {CLASS_NAMES[c]}"] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "support": support,
        }

    return {
        "accuracy": round(accuracy, 4),
        "macro_precision": round(float(np.mean(precisions)), 4),
        "macro_recall": round(float(np.mean(recalls)), 4),
        "macro_f1": round(float(np.mean(f1s)), 4),
        "quadratic_weighted_kappa": round(quadratic_weighted_kappa(yt, yp), 4),
        "focus_recall": {
            "grade_1_mild_npdr": per_class[f"1 - {CLASS_NAMES[1]}"]["recall"],
            "grade_3_severe_npdr": per_class[f"3 - {CLASS_NAMES[3]}"]["recall"],
            "grade_4_proliferative_dr": per_class[f"4 - {CLASS_NAMES[4]}"]["recall"],
        },
        "per_class": per_class,
    }


def _find_image_path(images_dir: Path, image_id: str) -> Path | None:
    direct = images_dir / image_id
    if direct.is_file():
        return direct
    for ext in SUPPORTED_EXTENSIONS:
        candidate = images_dir / f"{image_id}{ext}"
        if candidate.is_file():
            return candidate
    return None


def run_benchmark(
    csv_path: Path,
    images_dir: Path,
    checkpoint_path: Path,
    split_name: str,
    device: str = "auto",
) -> dict[str, Any]:
    predictor = DRPredictor(model_path=checkpoint_path, device_preference=device)
    if not predictor.load():
        raise RuntimeError(predictor.load_error or "Could not load ResNet50 checkpoint.")

    samples: list[tuple[Path, int]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            img_id = (row.get("id_code") or row.get("image") or row.get("filename") or "").strip()
            raw_label = (row.get("diagnosis") or row.get("label") or "").strip()
            if not img_id or raw_label == "":
                continue
            path = _find_image_path(images_dir, img_id)
            if path is not None:
                samples.append((path, int(raw_label)))

    if not samples:
        raise ValueError(f"No matching labeled images found using '{csv_path}' and '{images_dir}'.")

    quality_distribution = {"acceptable": 0, "warning": 0, "unsuitable": 0}
    results: list[dict[str, Any]] = []

    for exp in EXPERIMENTS:
        y_true: list[int] = []
        y_pred: list[int] = []
        prep_times: list[float] = []
        infer_times: list[float] = []

        t_exp = time.perf_counter()
        for img_path, label in samples:
            rgb, _ = load_and_validate_image(img_path, min_dimension=64)
            if exp["name"] == "original":
                q = compute_fundus_quality_metrics(rgb)
                quality_distribution[q["status"]] = quality_distribution.get(q["status"], 0) + 1

            processed, prep_info = run_fundus_pipeline(
                rgb,
                enable_crop=exp["enable_crop"],
                enable_clahe=exp["enable_clahe"],
                clahe_clip_limit=exp["clip_limit"],
            )
            pred = predictor.predict(processed)

            y_true.append(label)
            y_pred.append(pred["predicted_class"])
            prep_times.append(prep_info["preprocessing_time_ms"])
            infer_times.append(pred["inference_time_ms"])

        metrics = compute_metrics(y_true, y_pred)
        results.append(
            {
                "experiment": exp["name"],
                "config": exp,
                "num_samples": len(y_true),
                "mean_preprocessing_ms": round(float(np.mean(prep_times)), 2),
                "mean_inference_ms": round(float(np.mean(infer_times)), 2),
                "total_elapsed_s": round(time.perf_counter() - t_exp, 2),
                "metrics": metrics,
            }
        )

    return {
        "split": split_name,
        "checkpoint": checkpoint_path.name,
        "num_samples": len(samples),
        "quality_distribution_baseline": quality_distribution,
        "experiments": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark DR preprocessing pipelines on APTOS 2019.")
    parser.add_argument("--csv", required=True, type=Path, help="CSV with id_code,diagnosis columns")
    parser.add_argument("--images", required=True, type=Path, help="Directory containing fundus images")
    parser.add_argument("--split", choices=["val", "test"], default="val")
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    report = run_benchmark(
        csv_path=args.csv,
        images_dir=args.images,
        checkpoint_path=args.checkpoint,
        split_name=args.split,
        device=args.device,
    )
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"Benchmark report saved to {args.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
