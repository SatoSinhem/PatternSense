"""Keeps the pattern catalogue in the database in sync with ``patterns.json``.

The catalogue is reference data: the JSON file is the source of truth, the
database is a copy that the API can query. On startup the application calls
:func:`sync_catalogue`, which creates new patterns and updates changed ones,
so a database created by an older version picks up new content without
losing learners' progress.

Run manually with ``python -m app.seed.loader`` (``--reset`` drops all data).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from ..database import Base, SessionLocal, create_schema, engine
from ..factories import get_creator
from ..models import Pattern, Question
from ..repositories import PatternRepository

DATA_FILE = Path(__file__).with_name("patterns.json")

# Fields copied from the JSON file into an existing pattern on update.
CONTENT_FIELDS = ("name", "icon", "slogan", "description", "uses", "code", "life", "position", "analysis")


@dataclass(frozen=True)
class SyncReport:
    created: int = 0
    updated: int = 0


def load_raw_patterns(path: Path = DATA_FILE) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def seed(session: Session, raw_patterns: list[dict] | None = None) -> int:
    """Create every pattern through the category factories (empty database)."""
    raw_patterns = raw_patterns if raw_patterns is not None else load_raw_patterns()
    repository = PatternRepository(session)
    for position, data in enumerate(raw_patterns, start=1):
        repository.add(get_creator(data["category"]).create(data, position=position))
    session.commit()
    return len(raw_patterns)


def _question_key(questions: list[Question]) -> list[tuple]:
    return [(q.text, list(q.options), q.correct_index, q.explanation) for q in questions]


def sync_catalogue(session: Session, raw_patterns: list[dict] | None = None) -> SyncReport:
    """Insert new patterns and update changed ones, matching them by slug."""
    raw_patterns = raw_patterns if raw_patterns is not None else load_raw_patterns()
    repository = PatternRepository(session)
    existing = {pattern.slug: pattern for pattern in repository.list_all()}
    created = updated = 0

    for position, data in enumerate(raw_patterns, start=1):
        fresh: Pattern = get_creator(data["category"]).create(data, position=position)
        current = existing.get(fresh.slug)

        if current is None:
            repository.add(fresh)
            created += 1
            continue
        if current.category != fresh.category:
            raise ValueError(f"Category of '{fresh.slug}' cannot change ({current.category} -> {fresh.category})")

        changed = False
        for field in CONTENT_FIELDS:
            if getattr(current, field) != getattr(fresh, field):
                setattr(current, field, getattr(fresh, field))
                changed = True
        if _question_key(current.questions) != _question_key(fresh.questions):
            # Question ids are not referenced by stored results, so the set can be replaced.
            current.questions = [
                Question(text=q.text, options=list(q.options), correct_index=q.correct_index, explanation=q.explanation)
                for q in fresh.questions
            ]
            changed = True
        updated += changed

    session.commit()
    return SyncReport(created=created, updated=updated)


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronise the PatternSense catalogue")
    parser.add_argument("--reset", action="store_true", help="drop all tables (including progress) first")
    args = parser.parse_args()

    if args.reset:
        Base.metadata.drop_all(engine)
    create_schema()

    with SessionLocal() as session:
        report = sync_catalogue(session)
    print(f"Catalogue synchronised: {report.created} created, {report.updated} updated")


if __name__ == "__main__":
    main()
