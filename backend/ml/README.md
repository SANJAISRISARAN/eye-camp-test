# RetinaScreen AI — ML Module (`backend/ml`)

Dedicated PyTorch inference, preprocessing, and evaluation package decoupled from FastAPI routes and UI layers.

## Structure

- `checkpoints/` — Place trained `.pth` ResNet50 state_dict checkpoint(s). Currently active model: **`original_resnet50_final.pth`** (`model_version: resnet50-original-v1`).
- `inference/` — Architecture definition (`classes.py`), safe `weights_only=True` checkpoint loader (`model_loader.py`), and `DRPredictor` (`predictor.py`).
- `preprocessing/` — Image decoding/RGB validation (`image_validator.py`), exact training transforms (`transforms.py`), and OpenCV + NumPy fundus quality checks (`quality.py`).
- `evaluation/` — Saved test-set benchmark artifacts and `metrics_loader.py`.

## Model Architecture

```python
model = models.resnet50(weights=None)
model.fc = nn.Sequential(
    nn.Dropout(p=0.5),
    nn.Linear(2048, 5),
)
```

## Five Classification Classes

| ID | Label | Description |
| :---: | :--- | :--- |
| `0` | `No DR` | No Apparent Retinopathy |
| `1` | `Mild NPDR` | Mild Non-Proliferative DR |
| `2` | `Moderate NPDR` | Moderate Non-Proliferative DR |
| `3` | `Severe NPDR` | Severe Non-Proliferative DR |
| `4` | `Proliferative DR` | Proliferative DR |

## Replacing or Adding a Checkpoint Later

1. Copy your trained `.pth` state_dict file into `backend/ml/checkpoints/`.
2. Set `MODEL_PATH` and `MODEL_VERSION` in `backend/.env`.
3. Restart FastAPI; the checkpoint is loaded once during startup lifespan and validated against the ResNet50 architecture.

> If the checkpoint is missing or invalid, the backend **never fabricates predictions**—it reports `"loaded": false` on `/api/v1/health` and `/api/v1/predictions/model-status`, and returns HTTP `503` for inference requests.
