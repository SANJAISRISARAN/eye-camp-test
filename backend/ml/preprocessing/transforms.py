"""Exact image preprocessing pipeline matching ResNet50 training."""

from __future__ import annotations

import torch
from PIL import Image
from torchvision import transforms

IMAGE_SIZE: tuple[int, int] = (224, 224)
IMAGENET_MEAN: list[float] = [0.485, 0.456, 0.406]
IMAGENET_STD: list[float] = [0.229, 0.224, 0.225]


def get_inference_transforms() -> transforms.Compose:
    """Return the exact transforms used during model training and validation."""
    return transforms.Compose(
        [
            transforms.Resize(IMAGE_SIZE),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=IMAGENET_MEAN,
                std=IMAGENET_STD,
            ),
        ]
    )


_INFERENCE_TRANSFORM = get_inference_transforms()


def preprocess_for_inference(rgb_image: Image.Image) -> torch.Tensor:
    """Transform an RGB PIL image into a batched tensor of shape (1, 3, 224, 224)."""
    if rgb_image.mode != "RGB":
        rgb_image = rgb_image.convert("RGB")
    tensor = _INFERENCE_TRANSFORM(rgb_image)
    return tensor.unsqueeze(0)
