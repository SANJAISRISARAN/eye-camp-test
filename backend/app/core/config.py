"""Environment-driven application configuration using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import os

from dotenv import dotenv_values
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE_PATH = BACKEND_ROOT / ".env"
DEFAULT_CHECKPOINT_PATH = BACKEND_ROOT / "ml" / "checkpoints" / "original_resnet50_final.pth"


def _clean_env_value(value: object) -> str:
    cleaned = str(value).strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {'"', "'"}:
        cleaned = cleaned[1:-1].strip()
    return cleaned


def load_backend_env(env_path: Path = ENV_FILE_PATH) -> None:
    """Load backend/.env without overwriting valid existing deployment env vars.

    Precedence:
    1. Non-empty environment variables provided by the host/platform (e.g. Render).
    2. Non-empty values defined in backend/.env.
    """
    if not env_path.is_file():
        return
    file_values = dotenv_values(env_path, encoding="utf-8")
    for key, value in file_values.items():
        if not key or value is None:
            continue
        cleaned = _clean_env_value(value)
        if not cleaned:
            continue
        existing = os.environ.get(key)
        if existing is None or not existing.strip():
            os.environ[key] = cleaned


load_backend_env()


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "RetinaScreen AI API"
    app_version: str = "2.0.0"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # CORS (comma-separated origins in env or JSON list)
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )

    # ML Inference
    model_path: str = str(DEFAULT_CHECKPOINT_PATH)
    model_version: str = "resnet50-original-v1"
    torch_device: str = "auto"  # 'auto', 'cpu', or 'cuda'

    # Upload limits & configurable preprocessing defaults
    # Defaults keep exact original ResNet50 training preprocessing until validated on APTOS val split.
    max_upload_size_mb: int = 10
    min_image_dimension: int = 128
    max_image_dimension: int = 8192
    enable_fundus_crop: bool = False
    enable_clahe: bool = False
    clahe_clip_limit: float = 1.5
    clahe_tile_grid_size: int = 8

    # Supabase (backend-only secrets — NEVER expose service role key to frontend)
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_images_bucket: str = "retinal-images"
    supabase_reports_bucket: str = "screening-reports"
    signed_url_expiry_seconds: int = 3600

    # Report branding
    organization_name: str = "RetinaScreen AI Clinical Platform"

    @field_validator("debug", mode="before")
    @classmethod
    def _parse_debug(cls, value: object) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on", "debug"}
        return bool(value)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                import json

                parsed = json.loads(raw)
                return [str(o).strip() for o in parsed if str(o).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        return ["http://localhost:5173"]

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_service_role_key.strip())

    @property
    def resolved_model_path(self) -> Path:
        candidate = Path(self.model_path).expanduser()
        if not candidate.is_absolute():
            candidate = (BACKEND_ROOT / candidate).resolve()
        return candidate

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
