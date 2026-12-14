from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter

from ..schemas import ArchitectureEntry
from ..services.architecture_service import ArchitectureService

router = APIRouter(prefix="/api/architecture", tags=["architecture"])


@lru_cache(maxsize=1)
def _describe() -> list[ArchitectureEntry]:
    # Source code does not change while the server is running.
    return ArchitectureService().describe()


@router.get(
    "",
    response_model=list[ArchitectureEntry],
    summary="Design patterns used inside PatternSense, with real code fragments",
)
def get_architecture():
    return _describe()
