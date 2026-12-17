"""Read-only learning material: comparisons, Refactoring Lab, practical cases."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ..content_repository import ContentRepository, get_content_repository
from ..schemas import Case, Comparison, Refactoring

router = APIRouter(prefix="/api/learn", tags=["learning content"])

Content = Annotated[ContentRepository, Depends(get_content_repository)]


@router.get("/comparisons", response_model=list[Comparison], summary="Side-by-side pattern comparisons")
def comparisons(content: Content):
    return content.comparisons()


@router.get("/refactorings", response_model=list[Refactoring], summary="Before/after refactorings")
def refactorings(content: Content):
    return content.refactorings()


@router.get("/cases", response_model=list[Case], summary="Practical cases with code and UML")
def cases(content: Content):
    return content.cases()
