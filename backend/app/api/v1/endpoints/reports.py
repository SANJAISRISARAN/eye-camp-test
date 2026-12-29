"""PDF screening report generation and retrieval endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response

from ....core.config import Settings, get_settings
from ....core.security import AuthenticatedUser, require_doctor_or_admin
from ....schemas.common import PaginatedResponse
from ....schemas.report import ReportCreateRequest, ReportResponse
from ....services.prediction_service import PredictionService
from ....services.report_service import ReportService, build_screening_pdf
from ....services.storage_service import StorageService
from ....services.supabase_client import SupabaseClient, get_supabase_client
from ....utils.responses import paginate

router = APIRouter(prefix="/reports", tags=["Reports"])


def _get_report_service(
    settings: Settings = Depends(get_settings),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> ReportService:
    storage = StorageService(supabase, settings)
    predictions = PredictionService(supabase, storage)
    return ReportService(supabase, predictions, storage, settings)


@router.get(
    "",
    response_model=PaginatedResponse[ReportResponse],
    summary="List generated screening reports",
)
async def list_reports(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: ReportService = Depends(_get_report_service),
) -> dict:
    items, total = await service.list_reports(user, page=page, page_size=page_size)
    return paginate(items, total, page, page_size)


@router.post(
    "/generate",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate and store a PDF screening report in Supabase Storage",
)
async def generate_report(
    payload: ReportCreateRequest,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: ReportService = Depends(_get_report_service),
) -> dict:
    return await service.generate_and_store(
        prediction_id=payload.prediction_id,
        user=user,
        include_probabilities=payload.include_probabilities,
        additional_notes=payload.additional_notes,
    )


@router.get("/{report_id}", response_model=ReportResponse, summary="Get report metadata and signed URL")
async def get_report(
    report_id: str,
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    service: ReportService = Depends(_get_report_service),
) -> dict:
    return await service.get_report(report_id, user)


@router.get(
    "/prediction/{prediction_id}/download-pdf",
    summary="Stream a freshly generated clinical PDF report directly for download",
)
async def download_prediction_pdf(
    prediction_id: str,
    include_probabilities: bool = Query(default=True),
    user: AuthenticatedUser = Depends(require_doctor_or_admin),
    settings: Settings = Depends(get_settings),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> Response:
    storage = StorageService(supabase, settings)
    pred_service = PredictionService(supabase, storage)
    prediction = await pred_service.get_prediction(prediction_id, user)
    report_number = f"RS-DL-{prediction_id[:8].upper()}"

    pdf_bytes = build_screening_pdf(
        prediction=prediction,
        report_number=report_number,
        generated_by_name=user.full_name or user.email,
        organization_name=settings.organization_name,
        include_probabilities=include_probabilities,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report_number}.pdf"'},
    )
