"""Application-scoped ResNet50 inference service loaded once during FastAPI startup."""

from __future__ import annotations

import logging
from typing import Any

from PIL import Image

from ml.inference.predictor import DRPredictor
from ..core.config import Settings

logger = logging.getLogger(__name__)


class InferenceService:
    """Owns the single DRPredictor instance for the FastAPI process."""

    def __init__(self, settings: Settings) -> None:
        self.predictor = DRPredictor(
            model_path=settings.resolved_model_path,
            device_preference=settings.torch_device,
            model_version=settings.model_version,
        )

    def startup_load(self) -> None:
        """Load the trained checkpoint once at startup; log clearly if unavailable."""
        loaded = self.predictor.load()
        status = self.predictor.status()
        if loaded:
            logger.info(
                "Loaded %s (%s) on %s | keys=%s | size=%.2f MB",
                status["model_filename"],
                status["model_version"],
                status["device"],
                status["state_dict_keys"],
                status["file_size_mb"] or 0.0,
            )
        else:
            logger.warning(
                "ResNet50 checkpoint unavailable at startup: %s",
                status["error"],
            )

    def get_status(self) -> dict[str, Any]:
        return self.predictor.status()

    def predict(self, rgb_image: Image.Image) -> dict[str, Any]:
        return self.predictor.predict(rgb_image)
