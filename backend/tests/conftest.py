"""Shared fixtures.

The API tests use a temporary SQLite file (created before the application
is imported, because the engine is built at import time). Every test gets
its own random learner id, so tests do not affect each other.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import uuid

_TMP_DIR = tempfile.mkdtemp(prefix="patternsense-tests-")
os.environ["PATTERNSENSE_DB_URL"] = f"sqlite:///{_TMP_DIR}/test.db"
# Real deployments use the OWASP iteration count; tests only need speed.
os.environ["PATTERNSENSE_PASSWORD_ITERATIONS"] = "1000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Question  # noqa: E402
from app.seed.loader import load_raw_patterns, seed  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
    shutil.rmtree(_TMP_DIR, ignore_errors=True)


@pytest.fixture
def browser(client):
    """A separate client with its own cookie jar (one "browser" per test)."""
    from app import dependencies

    if dependencies._login_throttle is not None:
        dependencies._login_throttle.reset()
    with TestClient(app) as fresh:
        yield fresh


@pytest.fixture
def client_id() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def headers(client_id: str) -> dict[str, str]:
    return {"X-Client-Id": client_id}


@pytest.fixture
def session() -> Session:
    """A fresh in-memory database with the full catalogue for unit tests."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    seed(db)
    yield db
    db.close()
    engine.dispose()


CATALOGUE = load_raw_patterns()
TOTAL = len(CATALOGUE)
BY_CATEGORY = {
    category: sum(p["category"] == category for p in CATALOGUE)
    for category in ("creational", "structural", "behavioral")
}
QUESTIONS_BY_CATEGORY = {
    category: sum(len(p["questions"]) for p in CATALOGUE if p["category"] == category)
    for category in BY_CATEGORY
}


@pytest.fixture(scope="session")
def raw_patterns() -> list[dict]:
    return load_raw_patterns()


@pytest.fixture
def correct_answers():
    """Builds a list of correct answers for the given quiz questions."""
    from app.database import SessionLocal

    def build(questions: list[dict]) -> list[dict]:
        with SessionLocal() as db:
            return [
                {"question_id": q["id"], "selected": db.get(Question, q["id"]).correct_index}
                for q in questions
            ]

    return build
