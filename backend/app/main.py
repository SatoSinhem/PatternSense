"""Application entry point.

Start the server from the ``backend`` directory::

    uvicorn app.main:app --reload

Swagger UI is available at http://127.0.0.1:8000/docs.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .database import SessionLocal, create_schema
from .exceptions import AppError, TooManyRequestsError
from .routers import architecture, auth, learn, patterns, progress, quiz
from .seed.loader import sync_catalogue

logger = logging.getLogger("patternsense")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    added_columns = create_schema()
    if added_columns:
        logger.info("Added database columns: %s", ", ".join(added_columns))
    with SessionLocal() as session:
        report = sync_catalogue(session)
    if report.created or report.updated:
        logger.info("Catalogue synchronised: %s created, %s updated", report.created, report.updated)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description="REST API of PatternSense — an interactive guide to design patterns.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError):
        headers = {"Retry-After": str(exc.retry_after)} if isinstance(exc, TooManyRequestsError) else None
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message}, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError):
        # One readable message for the UI plus the full list for developers.
        errors = exc.errors()
        first = errors[0] if errors else {}
        field = ".".join(str(part) for part in first.get("loc", ()) if part not in ("body", "query"))
        message = f"{field}: {first.get('msg', 'invalid value')}" if field else first.get("msg", "")
        return JSONResponse(
            status_code=422,
            content={"detail": message, "errors": jsonable_encoder(errors)},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception):
        logger.exception("Unhandled error", exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(auth.router)
    app.include_router(patterns.router)
    app.include_router(quiz.router)
    app.include_router(progress.router)
    app.include_router(architecture.router)
    app.include_router(learn.router)

    @app.get("/api/health", tags=["system"], summary="Health check")
    def health():
        return {"status": "ok", "version": settings.version}

    # The frontend is plain static files served by the same server, so the
    # browser talks to the API without any CORS or proxy configuration.
    if settings.frontend_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")

    return app


app = create_app()
