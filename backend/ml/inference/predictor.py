"""Dedicated ResNet50 inference runner using torch.no_grad() and softmax."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from PIL import Image

from .classes import CLASS_METADATA, CLASS_NAMES, NUM_CLASSES
from .model_loader import ModelNotAvailableError, load_checkpoint
from ..preprocessing.transforms import preprocess_for_inference


class DRPredictor:
    """Thread-safe inference wrapper loaded once at FastAPI startup."""

    def __init__(
        self,
        model_path: str | Path,
        device_preference: str = "auto",
        model_version: str = "resnet50-v1",
    ) -> None:
        self.model_path = Path(model_path)
        self.device_preference = device_preference
        self.model_version = model_version
        self.model: nn.Module | None = None
        self.device: torch.device | None = None
        self.metadata: dict[str, Any] = {}
        self.load_error: str | None = None

    @property
    def is_loaded(self) -> bool:
        return self.model is not None and self.device is not None

    def load(self) -> bool:
        """Attempt to load the trained checkpoint without crashing app startup."""
        try:
            self.model, self.device, self.metadata = load_checkpoint(
                model_path=self.model_path,
                device_preference=self.device_preference,
            )
            self.metadata["model_version"] = self.model_version
            self.load_error = None
            return True
        except ModelNotAvailableError as exc:
            self.model = None
            self.device = None
            self.metadata = {
                "model_path": str(self.model_path),
                "model_version": self.model_version,
                "architecture": "ResNet50",
                "num_classes": NUM_CLASSES,
            }
            self.load_error = str(exc)
            return False

    def status(self) -> dict[str, Any]:
        """Return non-sensitive runtime status of the inference engine."""
        return {
            "loaded": self.is_loaded,
            "model_version": self.model_version,
            "architecture": self.metadata.get("architecture", "ResNet50"),
            "classifier_head": self.metadata.get(
                "classifier_head", "Sequential(Dropout(p=0.5), Linear(2048, 5))"
            ),
            "num_classes": NUM_CLASSES,
            "model_filename": self.metadata.get("model_filename", self.model_path.name),
            "checkpoint_format": self.metadata.get("checkpoint_format"),
            "checkpoint_epoch": self.metadata.get("checkpoint_epoch"),
            "val_accuracy": self.metadata.get("val_accuracy"),
            "val_macro_f1": self.metadata.get("val_macro_f1"),
            "val_qwk": self.metadata.get("val_qwk"),
            "file_size_mb": self.metadata.get("file_size_mb"),
            "state_dict_keys": self.metadata.get("state_dict_keys"),
            "total_parameters": self.metadata.get("total_parameters"),
            "device": self.metadata.get("device"),
            "torch_version": self.metadata.get("torch_version"),
            "input_size": self.metadata.get("input_size", "224x224 RGB"),
            "loaded_at": self.metadata.get("loaded_at"),
            "error": self.load_error,
        }

    def predict(self, rgb_image: Image.Image) -> dict[str, Any]:
        """Run forward inference with `torch.no_grad()` and softmax probabilities.

        Raises:
            ModelNotAvailableError: If no valid trained checkpoint is loaded.
        """
        if not self.is_loaded or self.model is None or self.device is None:
            raise ModelNotAvailableError(
                self.load_error
                or "ResNet50 model checkpoint is not loaded. Inference cannot proceed."
            )

        input_tensor = preprocess_for_inference(rgb_image).to(self.device)

        started = time.perf_counter()
        with torch.inference_mode():
            logits = self.model(input_tensor)
            probs_tensor = torch.softmax(logits, dim=1)[0]
        inference_ms = (time.perf_counter() - started) * 1000.0

        probs = probs_tensor.cpu().numpy().astype(float)
        predicted_class = int(np.argmax(probs))
        confidence = float(probs[predicted_class])
        class_info = CLASS_METADATA[predicted_class]

        probabilities_list: list[dict[str, Any]] = []
        probabilities_map: dict[str, float] = {}

        for idx in range(NUM_CLASSES):
            p_val = float(probs[idx])
            name = CLASS_NAMES[idx]
            probabilities_map[str(idx)] = round(p_val, 6)
            meta = CLASS_METADATA[idx]
            probabilities_list.append(
                {
                    "class_id": idx,
                    "label": name,
                    "full_name": meta["full_name"],
                    "display_label": meta["display_label"],
                    "severity": meta["severity"],
                    "urgency": meta["urgency"],
                    "probability": round(p_val, 6),
                    "probability_pct": round(p_val * 100.0, 2),
                    "color": meta["color"],
                    "is_predicted": idx == predicted_class,
                }
            )

        return {
            "predicted_class": predicted_class,
            "predicted_label": CLASS_NAMES[predicted_class],
            "predicted_full_name": class_info["full_name"],
            "display_label": class_info["display_label"],
            "severity": class_info["severity"],
            "urgency": class_info["urgency"],
            "referable_dr": predicted_class >= 2,
            "confidence": round(confidence, 6),
            "confidence_pct": round(confidence * 100.0, 2),
            "probabilities": probabilities_map,
            "all_classes": probabilities_list,
            "summary": class_info["summary"],
            "recommendation": class_info["recommendation"],
            "typical_findings": class_info["findings"],
            "model_version": self.model_version,
            "inference_time_ms": round(inference_ms, 2),
            "predicted_at": datetime.now(timezone.utc).isoformat(),
            "disclaimer": (
                "AI-assisted screening support only. This result is not a confirmed "
                "medical diagnosis and must be reviewed by a qualified ophthalmologist."
            ),
        }
