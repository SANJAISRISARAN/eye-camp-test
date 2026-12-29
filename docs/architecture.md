# RetinaScreen AI — System Architecture

## High-Level Overview

RetinaScreen AI is a decoupled, three-tier full-stack clinical screening platform:

```text
React + Vite + Tailwind (frontend/)
        │  Supabase Auth (JWT) + Axios REST (/api/v1)
        ▼
FastAPI Backend (backend/app/)
        ├── JWT & Role Verification (doctor / admin)
        ├── Dedicated PyTorch ResNet50 ML Engine (backend/ml/)
        ├── ReportLab PDF Generator
        └── Service-Role Supabase HTTP Client (httpx)
        │
        ▼
Supabase Platform (supabase/)
        ├── PostgreSQL (6 tables + RLS policies)
        ├── Supabase Authentication
        └── Private Storage Buckets (retinal-images, screening-reports)
```

## Key Architectural Decisions

1. **No Streamlit in Production Architecture** — The original Streamlit prototype (`app.py`, `model.py`) is preserved unmodified in `legacy/` for reference only.
2. **Isolated ML Module (`backend/ml/`)** — Exact ResNet50 architecture, `weights_only=True` checkpoint loading, exact `224×224` ImageNet preprocessing, and OpenCV/NumPy quality checks live separately from HTTP routes.
3. **Single Startup Model Load** — FastAPI loads `original_resnet50_final.pth` once in `lifespan`. If missing, the API stays online in degraded mode (`model.loaded = false`) and returns HTTP `503` on inference requests instead of fabricating predictions.
4. **Least-Privilege Security Boundary** — React uses only the public `VITE_SUPABASE_ANON_KEY`. FastAPI verifies Supabase JWTs, checks authoritative roles from `profiles`, and holds the private `SUPABASE_SERVICE_ROLE_KEY`.
5. **Private Clinical Assets** — Fundus photographs and generated PDF reports reside in private buckets (`public = false`) served via short-lived signed URLs.

## Legacy Migration Summary

| Legacy File / Artifact | New Location |
| :--- | :--- |
| `model.py` (`CLASS_NAMES`, `CLASS_METADATA`) | `backend/ml/inference/classes.py` |
| `model.py` (`build_model`, `load_model`) | `backend/ml/inference/model_loader.py` |
| `model.py` (`predict_image`) | `backend/ml/inference/predictor.py` |
| `model.py` (`load_and_validate_image`, `_convert_to_rgb`) | `backend/ml/preprocessing/image_validator.py` |
| `model.py` (`PREPROCESS_TRANSFORM`) | `backend/ml/preprocessing/transforms.py` |
| `model.py` (`_compute_quality_metrics`) | `backend/ml/preprocessing/quality.py` (enhanced with OpenCV Laplacian sharpness) |
| `models/original_resnet50_final.pth` | `backend/ml/checkpoints/original_resnet50_final.pth` |
| `outputs/evaluation/*` | `backend/ml/evaluation/*` |
| `assets/logo.png` | `frontend/src/assets/logo.png` & `frontend/public/logo.png` |
| `app.py` (Streamlit UI) | Replaced by `frontend/` (backup preserved in `legacy/app.py`) |
