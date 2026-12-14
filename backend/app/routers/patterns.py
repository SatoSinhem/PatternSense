from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from ..dependencies import OptionalClientId, get_pattern_service
from ..exceptions import BadRequestError
from ..schemas import (
    Category,
    CategoryInfo,
    ErrorOut,
    PatternDetail,
    PatternSummary,
    SearchMode,
    StatusFilterValue,
)
from ..services.pattern_service import PatternService

router = APIRouter(prefix="/api/patterns", tags=["patterns"])

Service = Annotated[PatternService, Depends(get_pattern_service)]


@router.get("", response_model=list[PatternSummary], summary="List, search and filter patterns")
def list_patterns(
    service: Service,
    client_id: OptionalClientId = None,
    q: Annotated[str, Query(max_length=60, description="Search text")] = "",
    mode: Annotated[SearchMode, Query(description="Search strategy")] = SearchMode.fulltext,
    category: Category | None = None,
    status: Annotated[
        StatusFilterValue | None, Query(description="Learning status filter (needs X-Client-Id)")
    ] = None,
):
    if status is not None and client_id is None:
        raise BadRequestError("The status filter requires the X-Client-Id header")
    return service.search(
        query=q,
        mode=mode.value,
        category=category.value if category else None,
        status=status.value if status else None,
        client_id=client_id,
    )


@router.get("/categories", response_model=list[CategoryInfo], summary="Pattern categories")
def list_categories(service: Service):
    return service.categories()


@router.get(
    "/{slug}",
    response_model=PatternDetail,
    responses={404: {"model": ErrorOut}},
    summary="Full information about one pattern",
)
def get_pattern(slug: str, service: Service):
    return service.get(slug)
