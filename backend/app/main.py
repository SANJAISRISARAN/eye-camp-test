"""RetinaScreen AI FastAPI application entrypoint.

Loads the configured ResNet50 checkpoint once during lifespan startup and exposes
versioned REST endpoints under `/api/v1`.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.v1.router import api_router
from .core.config import get_settings
from .core.logging import configure_logging
from .middleware.error_handler import register_exception_handlers
from .middleware.request_logging import RequestLoggingMiddleware
from .services.inference_service import InferenceService


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(debug=settings.debug)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Load trained ResNet50 weights ONCE at startup (gracefully handles missing checkpoint)
        inference_service = InferenceService(settings)
        inference_service.startup_load()
        app.state.inference_service = inference_service
        yield

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Full-stack Diabetic Retinopathy Screening API powered by PyTorch ResNet50, "
            "Supabase PostgreSQL/Auth/Storage, and ReportLab PDF reporting. "
            "AI predictions are screening support only, not confirmed medical diagnoses."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
    application.add_middleware(RequestLoggingMiddleware)

    register_exception_handlers(application)
    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.get("/", tags=["Root"])
    async def root() -> dict:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": f"{settings.api_v1_prefix}/health",
        }

    return application


app = create_app()
