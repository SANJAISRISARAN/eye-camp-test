"""Load real saved evaluation metrics from CSV artifacts in backend/ml/evaluation/."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

DEFAULT_EVAL_DIR = Path(__file__).resolve().parent


def load_evaluation_summary(eval_dir: Path | None = None) -> dict[str, Any]:
    """Return validated test metrics, per-class report, confusion matrix, and experiments."""
    base = eval_dir or DEFAULT_EVAL_DIR
    result: dict[str, Any] = {
        "available": False,
        "final_metrics": None,
        "classification_report": [],
        "confusion_matrix": None,
        "experiment_comparison": [],
        "artifacts": {
            "confusion_matrix_png": (base / "confusion_matrix.png").is_file(),
            "roc_curve_png": (base / "roc_curve.png").is_file(),
        },
    }

    fm_path = base / "final_metrics.csv"
    if fm_path.is_file():
        df = pd.read_csv(fm_path)
        if not df.empty:
            row = df.iloc[0].to_dict()
            result["final_metrics"] = {
                "test_accuracy": float(row.get("Test_Accuracy", 0.0)),
                "macro_precision": float(row.get("Macro_Precision", 0.0)),
                "macro_recall": float(row.get("Macro_Recall", 0.0)),
                "macro_f1": float(row.get("Macro_F1", 0.0)),
                "macro_roc_auc_ovr": float(row.get("Macro_ROC_AUC_OVR", 0.0)),
                "test_images": int(row.get("Test_Images", 0)),
            }
            result["available"] = True

    cr_path = base / "classification_report.csv"
    if cr_path.is_file():
        df = pd.read_csv(cr_path, index_col=0)
        rows = []
        for idx_name, series in df.iterrows():
            rows.append(
                {
                    "label": str(idx_name),
                    "precision": round(float(series.get("precision", 0.0)), 4),
                    "recall": round(float(series.get("recall", 0.0)), 4),
                    "f1_score": round(float(series.get("f1-score", 0.0)), 4),
                    "support": float(series.get("support", 0.0)),
                }
            )
        result["classification_report"] = rows
        result["available"] = True

    cm_path = base / "confusion_matrix.csv"
    if cm_path.is_file():
        df = pd.read_csv(cm_path, index_col=0)
        result["confusion_matrix"] = {
            "labels": [str(c) for c in df.columns],
            "matrix": df.values.astype(int).tolist(),
        }
        result["available"] = True

    exp_path = base / "experiment_comparison.csv"
    if exp_path.is_file():
        df = pd.read_csv(exp_path)
        result["experiment_comparison"] = [
            {
                "model": str(r["Model"]),
                "validation_accuracy": float(r["Validation Accuracy"]),
                "validation_macro_f1": float(r["Validation Macro F1"]),
            }
            for _, r in df.iterrows()
        ]
        result["available"] = True

    return result
