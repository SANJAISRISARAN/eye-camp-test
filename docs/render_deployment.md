# RetinaScreen AI — Render Deployment Guide

This guide covers automated deployment to **Render** using **Render Blueprints (`render.yaml`)** and **GitHub Actions CI (`.github/workflows/ci.yml`)** with the existing **ResNet50** model and existing **Supabase** project.

- **No Docker**
- **No Gmail OAuth / Resend**
- **No new Supabase database**
- **Active model:** `backend/ml/checkpoints/original_resnet50_final.pth` (ResNet50, 5 DR classes, 90.02 MB)

---

## 1. Fix for `Could not import module "main"`

The FastAPI application lives at `backend/app/main.py`, **not** `main.py` at the repository root.

- **Root directory:** `backend`
- **FastAPI entry point:** `app.main:app`
- **Local startup command:**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```
- **Render production start command:**
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```

---

## 2. Connect GitHub & Deploy via Render Blueprint

1. Push your latest `main` branch to GitHub (`https://github.com/SANJAISRISARAN/eye-camp-test`).
2. Log in to **Render Dashboard** → **New +** → **Blueprint**.
3. Select repository **`SANJAISRISARAN/eye-camp-test`**, branch **`main`**.
4. Render automatically detects root-level `render.yaml` and creates:
   - **`retinascreen-ai-backend`** (Python Web Service, `rootDir: backend`)
   - **`retinascreen-ai-frontend`** (Static Site, `rootDir: frontend`)
5. Fill in the `sync: false` environment variables prompted during Blueprint setup (see Section 3).
6. Click **Apply**.

---

## 3. Required Environment Variables

### Backend (`retinascreen-ai-backend`)
| Variable | Required | Value / Notes |
|---|---|---|
| `CORS_ORIGINS` | Yes | Exact frontend URL, e.g. `https://retinascreen-ai-frontend.onrender.com` (no trailing slash) |
| `SUPABASE_URL` | Yes | Your Supabase project URL |
| `SUPABASE_ANON_KEY` | Yes | Your Supabase anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | **Backend-only secret** — never add to frontend |
| `SUPABASE_JWT_SECRET` | Yes | Your Supabase JWT secret |

Already pre-configured in `render.yaml`: `PYTHON_VERSION=3.11.9`, `MODEL_PATH=ml/checkpoints/original_resnet50_final.pth`, `MODEL_VERSION=resnet50-original-v1`, `TORCH_DEVICE=cpu`, `SUPABASE_IMAGES_BUCKET=retinal-images`, `SUPABASE_REPORTS_BUCKET=screening-reports`, `ENVIRONMENT=production`, `DEBUG=false`.

### Frontend (`retinascreen-ai-frontend`)
| Variable | Required | Value / Notes |
|---|---|---|
| `VITE_API_BASE_URL` | Yes | `https://retinascreen-ai-backend.onrender.com/api/v1` |
| `VITE_SUPABASE_URL` | Yes | Your Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Yes | Your Supabase public anon key (safe for browser) |

---

## 4. Automatic Deployment After CI Passes

`.github/workflows/ci.yml` runs on every push to `main` / `develop` and pull request to `main`:
- **`backend`**: installs `backend/requirements-render.txt` (CPU-only PyTorch), validates `app.main:app` import + `/api/v1/health`, runs `pytest -v`.
- **`frontend`**: runs `npm ci` and `npm run build`.
- **`deploy-config`**: validates `render.yaml` YAML syntax and verifies no `.env` file is tracked in Git.

To gate Render deploys on GitHub Actions CI:
1. In Render Dashboard → open each service → **Settings** → **Build & Deploy**.
2. Set **Auto-Deploy** to **After CI Checks Pass**.

---

## 5. Health-Check Verification

After deployment finishes, open:
```text
https://retinascreen-ai-backend.onrender.com/api/v1/health
```
Confirm:
- `"status": "ok"`
- `"model.loaded": true`
- `"model.model_filename": "original_resnet50_final.pth"`
- `"model.architecture": "ResNet50"`
- `"model.num_classes": 5`
- `"supabase_configured": true`

---

## 6. Model Checkpoint & Render Free 512 MB RAM Limit

- **Checkpoint path:** `backend/ml/checkpoints/original_resnet50_final.pth` (`90.02 MB`, already in GitHub).
- **Measured local RAM (Windows Python 3.11 + CPU PyTorch 2.16.0):**
  - Baseline Python: `15.71 MB`
  - After importing `app.main:app`: `347.93 MB`
  - After loading ResNet50 checkpoint: `532.54 MB` (peak `533.54 MB`)
  - After 1st inference: `544.46 MB`
  - After 5 repeated inferences: `467.70 MB` (peak `545.10 MB`)
- **Important warning:** Render Free Web Services enforce a **512 MB RAM hard limit**. Even with `backend/requirements-render.txt` (CPU-only PyTorch, `opencv-python-headless`, no unused `pandas`/`supabase` SDK) and `gc.collect()` after checkpoint loading, PyTorch + ResNet50 is very close to or above 512 MB and may hit **OOM (`exit code 137`)** under Render Free.
- **If OOM occurs on Render Free:** Upgrade only `retinascreen-ai-backend` to **Render Standard (2 GB RAM)** while keeping `retinascreen-ai-frontend` free as a Static Site.

---

## 7. Troubleshooting

- **`Could not import module "main"`** → Verify **Root Directory** is `backend` and **Start Command** is `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **CORS error in browser** → Confirm `CORS_ORIGINS` matches your exact `https://...onrender.com` frontend URL (no trailing slash).
- **Frontend calls `localhost:8000`** → Confirm `VITE_API_BASE_URL` is set on the frontend Static Site and trigger a manual rebuild (Vite embeds `VITE_*` at build time).
- **Refresh returns 404 on `/patients` or `/dashboard`** → Verify the SPA rewrite rule (`/* -> /index.html`) is active under Render Static Site **Redirects/Rewrites**.
- **OOM / Exit code 137** → See Section 6 (512 MB RAM limit).
