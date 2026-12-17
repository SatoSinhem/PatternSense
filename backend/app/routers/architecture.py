from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter

from ..schemas import ArchitectureDecision, ArchitectureEntry, DesignPrinciple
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


@lru_cache(maxsize=1)
def _principles() -> list[DesignPrinciple]:
    return ArchitectureService().principles()


@router.get(
    "/principles",
    response_model=list[DesignPrinciple],
    summary="OOP and SOLID principles, shown on real code of the project",
)
def get_principles():
    return _principles()


@router.get(
    "/decisions",
    response_model=list[ArchitectureDecision],
    summary="Architecture decisions with alternatives and reasons",
)
def get_decisions():
    return ArchitectureService().decisions()
