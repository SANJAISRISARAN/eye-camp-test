"""Exact ResNet50 architecture construction and safe checkpoint loading.

Supports both:
- Raw PyTorch state dictionaries (e.g. `original_resnet50_final.pth`).
- Training checkpoint dictionaries containing `model_state_dict` and optional
  training metadata such as `epoch`, `val_macro_f1`, `val_qwk`.

Always loads with:
- `weights_only=True` (safe deserialization)
- `strict=True` (exact architecture compatibility verification)
- `model.eval()`
"""

from __future__ import annotations

import gc
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
from torchvision import models

from .classes import NUM_CLASSES
from ..preprocessing.transforms import IMAGE_SIZE


class ModelNotAvailableError(RuntimeError):
    """Raised when the configured model checkpoint is missing or invalid."""


def get_device(preferred: str = "auto") -> torch.device:
    """Resolve torch device from configuration ('auto', 'cpu', 'cuda')."""
    choice = preferred.strip().lower()
    if choice == "cuda":
        if torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("cpu")
    if choice == "cpu":
        return torch.device("cpu")
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def build_resnet50_model(num_classes: int = NUM_CLASSES) -> nn.Module:
    """Construct the exact ResNet50 classifier architecture used in training."""
    model = models.resnet50(weights=None)
    model.fc = nn.Sequential(
        nn.Dropout(p=0.5),
        nn.Linear(2048, num_classes),
    )
    return model


def _extract_state_dict(checkpoint: Any) -> tuple[dict[str, Any], str, dict[str, Any]]:
    """Extract tensor state_dict and safe training metadata from a checkpoint object."""
    if not isinstance(checkpoint, dict):
        raise ModelNotAvailableError(
            f"Unexpected checkpoint format: expected dict, got {type(checkpoint).__name__}."
        )

    extra_meta: dict[str, Any] = {}
    if "model_state_dict" in checkpoint and isinstance(checkpoint["model_state_dict"], dict):
        state_dict = checkpoint["model_state_dict"]
        ckpt_format = "training_checkpoint"
        if "epoch" in checkpoint and isinstance(checkpoint["epoch"], (int, float)):
            extra_meta["checkpoint_epoch"] = int(checkpoint["epoch"])
        if "val_macro_f1" in checkpoint and isinstance(checkpoint["val_macro_f1"], (int, float)):
            extra_meta["val_macro_f1"] = round(float(checkpoint["val_macro_f1"]), 4)
        if "val_qwk" in checkpoint and isinstance(checkpoint["val_qwk"], (int, float)):
            extra_meta["val_qwk"] = round(float(checkpoint["val_qwk"]), 4)
        history = checkpoint.get("history")
        if isinstance(history, dict):
            val_acc_hist = history.get("val_accuracy")
            if isinstance(val_acc_hist, list) and val_acc_hist:
                last_acc = val_acc_hist[-1]
                if isinstance(last_acc, (int, float)):
                    extra_meta["val_accuracy"] = round(float(last_acc), 4)
        return state_dict, ckpt_format, extra_meta

    return checkpoint, "state_dict", extra_meta


def load_checkpoint(
    model_path: str | Path,
    device_preference: str = "auto",
) -> tuple[nn.Module, torch.device, dict[str, Any]]:
    """Safely load and verify a trained ResNet50 checkpoint with strict=True.

    Raises:
        ModelNotAvailableError: If the checkpoint file does not exist or cannot be loaded.
    """
    path = Path(model_path).expanduser()
    if not path.is_file():
        raise ModelNotAvailableError(
            f"Model checkpoint not found at '{path}'. "
            "Place your trained ResNet50 .pth checkpoint at that path or update MODEL_PATH."
        )

    device = get_device(device_preference)
    model = build_resnet50_model(num_classes=NUM_CLASSES)

    try:
        raw_checkpoint = torch.load(
            path,
            map_location=device,
            weights_only=True,
        )
    except Exception as exc:
        raise ModelNotAvailableError(
            f"Failed to deserialize checkpoint '{path.name}': {exc}"
        ) from exc

    state_dict, ckpt_format, extra_meta = _extract_state_dict(raw_checkpoint)

    try:
        model.load_state_dict(state_dict, strict=True)
    except RuntimeError as exc:
        raise ModelNotAvailableError(
            f"Checkpoint '{path.name}' is incompatible with ResNet50(Dropout(0.5), Linear(2048, 5)): {exc}"
        ) from exc

    model.to(device)
    model.eval()

    total_params = sum(p.numel() for p in model.parameters())
    file_size_mb = path.stat().st_size / (1024 * 1024)
    state_dict_key_count = len(state_dict)

    # Free temporary deserialized checkpoint tensors immediately (helps low-RAM hosts)
    del raw_checkpoint, state_dict
    gc.collect()

    metadata: dict[str, Any] = {
        "model_path": str(path),
        "model_filename": path.name,
        "checkpoint_format": ckpt_format,
        "architecture": "ResNet50",
        "classifier_head": "Sequential(Dropout(p=0.5), Linear(2048, 5))",
        "num_classes": NUM_CLASSES,
        "state_dict_keys": state_dict_key_count,
        "total_parameters": total_params,
        "file_size_mb": round(file_size_mb, 2),
        "device": str(device).upper(),
        "torch_version": torch.__version__,
        "input_size": f"{IMAGE_SIZE[0]}x{IMAGE_SIZE[1]} RGB",
        "loaded_at": datetime.now(timezone.utc).isoformat(),
        **extra_meta,
    }

    return model, device, metadata
