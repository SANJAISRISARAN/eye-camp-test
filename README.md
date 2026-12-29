# RetinaScreen AI — Full-Stack Diabetic Retinopathy Screening Platform

A modular, production-oriented **React + Vite + FastAPI + Supabase + PyTorch (ResNet50)** web application for five-class diabetic retinopathy (DR) screening support.

> **Medical Disclaimer:** AI predictions are screening support only and are **not** confirmed medical diagnoses. All findings require evaluation by a qualified ophthalmologist.

## Architecture

- **`frontend/`** — React 18, Vite, Tailwind CSS, React Router DOM, Axios, Recharts, Lucide React (white & subtle blue clinical UI)
- **`backend/`** — FastAPI, Pydantic v2, PyTorch, Torchvision, Pillow, OpenCV, ReportLab PDF reporting
- **`backend/ml/`** — Isolated ResNet50 inference, preprocessing, OpenCV quality checks, saved evaluation metrics, and `checkpoints/original_resnet50_final.pth`
- **`supabase/`** — PostgreSQL schema migrations (`profiles`, `patients`, `retinal_images`, `predictions`, `clinical_reviews`, `screening_reports`), RLS policies, and private Storage buckets
- **`docs/`** — Architecture, API, database schema, and setup guides
- **`legacy/`** — Preserved backup of the original Streamlit prototype (no Streamlit is used in the new architecture)

## Five DR Classification Grades

- `0 — No DR`
- `1 — Mild NPDR`
- `2 — Moderate NPDR`
- `3 — Severe NPDR`
- `4 — Proliferative DR`

## Quick Links

- [Architecture Overview](docs/architecture.md)
- [API Documentation](docs/api_documentation.md)
- [Database Schema](docs/database_schema.md)
- [Setup Guide](docs/setup_guide.md)
- [ML Module README](backend/ml/README.md)
- [Supabase Setup README](supabase/README.md)

## Getting Started

Dependencies are **not** auto-installed and servers are **not** auto-started. Follow [`docs/setup_guide.md`](docs/setup_guide.md) to configure Supabase, install `backend/requirements.txt` (including `reportlab`), run `npm install` in `frontend/`, and launch both services.
