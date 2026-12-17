"""Learning content: pattern comparisons, refactorings and practical cases.

Design pattern: **Repository** (over files instead of a database table).

The material is edited as JSON files in ``app/content`` and is the same for
every learner, so it does not belong in SQLite. ``ContentRepository`` hides
where the data comes from: it reads each file once, validates it with the
Pydantic schemas (a broken file fails loudly at the first request and in the
tests) and returns typed objects. The routers do not know about files.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, TypeAdapter

from .schemas import Case, Comparison, Refactoring

CONTENT_DIR = Path(__file__).resolve().parent / "content"

ItemT = TypeVar("ItemT", bound=BaseModel)


class ContentRepository:
    def __init__(self, directory: Path = CONTENT_DIR) -> None:
        self.directory = directory
        self._cache: dict[str, list] = {}
        self._lock = threading.Lock()

    def comparisons(self) -> list[Comparison]:
        return self._load("comparisons", Comparison)

    def refactorings(self) -> list[Refactoring]:
        return self._load("refactorings", Refactoring)

    def cases(self) -> list[Case]:
        return self._load("cases", Case)

    def _load(self, name: str, model: type[ItemT]) -> list[ItemT]:
        with self._lock:
            if name not in self._cache:
                raw = json.loads((self.directory / f"{name}.json").read_text(encoding="utf-8"))
                items = TypeAdapter(list[model]).validate_python(raw)
                slugs = [item.slug for item in items]
                if len(slugs) != len(set(slugs)):
                    raise ValueError(f"{name}.json contains duplicate slugs")
                self._cache[name] = items
            return self._cache[name]


_default_repository = ContentRepository()


def get_content_repository() -> ContentRepository:
    """FastAPI dependency: the files are read once per process."""
    return _default_repository
