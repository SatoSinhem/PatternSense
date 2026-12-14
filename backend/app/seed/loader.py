"""Fills the database with the pattern catalogue from ``patterns.json``.

Run manually with ``python -m app.seed.loader --reset`` (from ``backend/``);
the application also calls :func:`seed_if_empty` on startup.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy.orm import Session

from ..database import Base, SessionLocal, engine
from ..factories import get_creator
from ..repositories import PatternRepository

DATA_FILE = Path(__file__).with_name("patterns.json")


def load_raw_patterns(path: Path = DATA_FILE) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def seed(session: Session, raw_patterns: list[dict] | None = None) -> int:
    """Create pattern objects through the category factories and save them."""
    raw_patterns = raw_patterns if raw_patterns is not None else load_raw_patterns()
    repository = PatternRepository(session)
    for position, data in enumerate(raw_patterns, start=1):
        pattern = get_creator(data["category"]).create(data, position=position)
        repository.add(pattern)
    session.commit()
    return len(raw_patterns)


def seed_if_empty(session: Session) -> int:
    if PatternRepository(session).count() > 0:
        return 0
    return seed(session)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the PatternSense database")
    parser.add_argument("--reset", action="store_true", help="drop all tables before seeding")
    args = parser.parse_args()

    if args.reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with SessionLocal() as session:
        created = seed_if_empty(session)
    print(f"Seeded {created} patterns" if created else "Database already contains patterns")


if __name__ == "__main__":
    main()
