"""Quality of the catalogue data and its synchronisation with the database."""

import copy
import subprocess
import sys

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

from app.database import create_schema
from app.factories import slugify
from app.repositories import PatternRepository
from app.seed.loader import sync_catalogue
from tests.conftest import CATALOGUE

GOF = {
    "creational": {"Singleton", "Factory Method", "Abstract Factory", "Builder", "Prototype"},
    "structural": {"Adapter", "Bridge", "Composite", "Decorator", "Facade", "Flyweight", "Proxy"},
    "behavioral": {
        "Chain of Responsibility", "Command", "Interpreter", "Iterator", "Mediator", "Memento",
        "Observer", "State", "Strategy", "Template Method", "Visitor",
    },
}


def test_catalogue_contains_all_23_gof_patterns():
    actual = {category: {p["name"] for p in CATALOGUE if p["category"] == category} for category in GOF}
    assert actual == GOF


@pytest.mark.parametrize("pattern", CATALOGUE, ids=lambda p: p["name"])
def test_code_example_runs(pattern):
    """Every Python example shown to learners must actually work."""
    result = subprocess.run(
        [sys.executable, "-I", "-c", pattern["code"]], capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("pattern", CATALOGUE, ids=lambda p: p["name"])
def test_analysis_is_complete(pattern):
    analysis = pattern["analysis"]
    assert len(analysis["pros"]) >= 2
    assert len(analysis["cons"]) >= 2
    assert analysis["alternatives"]
    slugs = {slugify(p["name"]) for p in CATALOGUE}
    assert set(analysis["related"]) <= slugs - {slugify(pattern["name"])}


def test_sync_inserts_new_and_updates_changed_patterns(session):
    repo = PatternRepository(session)
    data = copy.deepcopy(CATALOGUE)
    data[0]["slogan"] = "Changed slogan"
    data[0]["questions"] = data[0]["questions"][:1]
    data.append({**copy.deepcopy(CATALOGUE[1]), "name": "Brand New", "slug": None})

    report = sync_catalogue(session, data)

    assert report.created == 1
    assert report.updated == 1
    singleton = repo.get_by_slug("singleton")
    assert singleton.slogan == "Changed slogan"
    assert len(singleton.questions) == 1
    assert repo.get_by_slug("brand-new") is not None


def test_sync_is_idempotent(session):
    assert sync_catalogue(session).created == 0
    assert sync_catalogue(session).updated == 0


def test_sync_refuses_category_change(session):
    data = copy.deepcopy(CATALOGUE)
    data[0]["category"] = "behavioral"
    with pytest.raises(ValueError, match="cannot change"):
        sync_catalogue(session, data)


def test_create_schema_adds_missing_nullable_column():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    create_schema(engine)
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE patterns DROP COLUMN analysis"))

    added = create_schema(engine)

    assert added == ["patterns.analysis"]
    assert "analysis" in {c["name"] for c in inspect(engine).get_columns("patterns")}
