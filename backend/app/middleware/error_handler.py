"""Global exception handlers returning structured JSON error payloads."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ml.inference.model_loader import ModelNotAvailableError
from ..services.supabase_client import SupabaseAPIError, SupabaseNotConfiguredError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent exception handlers to the FastAPI application."""

    @app.exception_handler(ModelNotAvailableError)
    async def model_unavailable_handler(_request: Request, exc: ModelNotAvailableError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "model_unavailable",
                "detail": str(exc),
            },
        )

    @app.exception_handler(SupabaseNotConfiguredError)
    async def supabase_not_configured_handler(
        _request: Request, exc: SupabaseNotConfiguredError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "database_not_configured",
                "detail": str(exc),
            },
        )

    @app.exception_handler(SupabaseAPIError)
    async def supabase_api_error_handler(_request: Request, exc: SupabaseAPIError) -> JSONResponse:
        logger.warning("Supabase API error (%s): %s", exc.status_code, exc.detail)
        mapped = exc.status_code if 400 <= exc.status_code < 500 else status.HTTP_502_BAD_GATEWAY
        return JSONResponse(
            status_code=mapped,
            content={
                "error": "database_error",
                "detail": exc.detail,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        safe_errors = jsonable_encoder(
            exc.errors(),
            custom_encoder={Exception: str},
        )
        detail = "Request validation failed."
        if safe_errors and isinstance(safe_errors[0], dict) and safe_errors[0].get("msg"):
            detail = str(safe_errors[0]["msg"])
        return JSONResponse(
            status_code=422,
            content={
                "error": "validation_error",
                "detail": detail,
                "fields": safe_errors,
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "http_error",
                "detail": exc.detail,
            },
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "detail": "An unexpected internal error occurred.",
            },
        )
