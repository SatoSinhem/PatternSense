from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ..dependencies import ClientId, get_dashboard_service, get_progress_service
from ..schemas import DashboardOut, ErrorOut, ProgressOut
from ..services.dashboard_service import DashboardService
from ..services.progress_service import ProgressService

router = APIRouter(prefix="/api", tags=["progress"])

Progress = Annotated[ProgressService, Depends(get_progress_service)]
Dashboard = Annotated[DashboardService, Depends(get_dashboard_service)]


@router.get("/progress", response_model=ProgressOut, summary="Learner progress")
def get_progress(client_id: ClientId, service: Progress):
    return service.get(client_id)


@router.post(
    "/progress/{slug}",
    response_model=ProgressOut,
    responses={404: {"model": ErrorOut}},
    summary="Mark a pattern as studied (idempotent)",
)
def mark_studied(slug: str, client_id: ClientId, service: Progress):
    return service.mark_studied(client_id, slug)


@router.delete("/progress", response_model=ProgressOut, summary="Reset progress and quiz history")
def reset_progress(client_id: ClientId, service: Progress):
    return service.reset(client_id)


@router.get("/dashboard", response_model=DashboardOut, summary="Statistics for the dashboard")
def get_dashboard(client_id: ClientId, service: Dashboard):
    return service.build(client_id)
