# RetinaScreen AI — Setup Guide

## Prerequisites

- Python 3.11 or 3.12
- Node.js 18+ (detected: v24.11.0) & npm 10+
- A Supabase project (PostgreSQL + Auth + Storage)

## 1. Configure Supabase

1. Create a project in the [Supabase Dashboard](https://supabase.com/dashboard).
2. Run the SQL migrations **in order** inside the SQL Editor:
   - `supabase/migrations/001_initial_schema.sql`
   - `supabase/migrations/002_rls_policies.sql`
   - `supabase/migrations/003_storage_buckets.sql`
3. Register your first account, then promote it to `admin` using the SQL snippet in `supabase/seed.sql`.

## 2. Backend Setup (`backend/`)

```powershell
cd D:\DR_Final_Results\Diabetic_Retinopathy_Project\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set:
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_ROLE_KEY` (backend only!)
- `SUPABASE_JWT_SECRET`
- `MODEL_PATH` (already points to `ml/checkpoints/original_resnet50_final.pth`)

Run FastAPI manually when ready:
```powershell
uvicorn app.main:app --reload --port 8000
```

## 3. Frontend Setup (`frontend/`)

```powershell
cd D:\DR_Final_Results\Diabetic_Retinopathy_Project\frontend
npm install
Copy-Item .env.example .env
```

Edit `frontend/.env` and set:
- `VITE_API_BASE_URL=http://localhost:8000/api/v1`
- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_ANON_KEY` (public anon key only!)

Run Vite manually when ready:
```powershell
npm run dev
```

## 4. Verify ML & API Tests

```powershell
cd D:\DR_Final_Results\Diabetic_Retinopathy_Project\backend
pytest
```
