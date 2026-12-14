from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from ..config import get_settings
from ..dependencies import ClientId, get_quiz_service
from ..schemas import Category, ErrorOut, QuizOut, QuizResultOut, QuizSubmitIn
from ..services.quiz_service import QuizService

router = APIRouter(prefix="/api/quiz", tags=["quiz"])

Service = Annotated[QuizService, Depends(get_quiz_service)]
MAX_SIZE = get_settings().max_quiz_size


@router.get(
    "",
    response_model=QuizOut,
    responses={404: {"model": ErrorOut}},
    summary="Generate a quiz (correct answers are not included)",
)
def generate_quiz(
    service: Service,
    pattern: Annotated[str | None, Query(max_length=60, description="Pattern slug")] = None,
    category: Annotated[Category | None, Query(description="Only for a mixed quiz")] = None,
    size: Annotated[int | None, Query(ge=1, le=MAX_SIZE)] = None,
):
    return service.generate(pattern_slug=pattern, category=category.value if category else None, size=size)


@router.post(
    "/submit",
    response_model=QuizResultOut,
    status_code=201,
    responses={400: {"model": ErrorOut}, 404: {"model": ErrorOut}},
    summary="Submit answers, get the graded result",
)
def submit_quiz(payload: QuizSubmitIn, client_id: ClientId, service: Service):
    return service.submit(client_id, payload.pattern_slug, payload.answers)
