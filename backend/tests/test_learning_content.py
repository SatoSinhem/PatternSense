"""Learning content: validation, consistency with the catalogue, runnable code."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest
from pydantic import ValidationError

from app.content_repository import ContentRepository
from app.factories import slugify
from tests.conftest import CATALOGUE

REPO = ContentRepository()
CATEGORY_BY_SLUG = {pattern.get("slug") or slugify(pattern["name"]): pattern["category"] for pattern in CATALOGUE}
SLUGS = set(CATEGORY_BY_SLUG)


def run_python(code: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=30)


def test_api_returns_all_sections(client):
    for section, minimum in (("comparisons", 6), ("refactorings", 6), ("cases", 3)):
        response = client.get(f"/api/learn/{section}")
        assert response.status_code == 200
        assert len(response.json()) >= minimum


def test_uml_relations_are_serialised_with_from_and_to(client):
    relation = client.get("/api/learn/cases").json()[0]["uml"]["relations"][0]
    assert {"from", "to", "kind"} <= relation.keys()


def test_referenced_patterns_exist():
    referenced = set()
    for comparison in REPO.comparisons():
        referenced.update(comparison.patterns)
    for refactoring in REPO.refactorings():
        if refactoring.pattern:
            referenced.add(refactoring.pattern)
    for case in REPO.cases():
        referenced.update(case.patterns)
    assert referenced <= SLUGS, referenced - SLUGS


def test_refactorings_cover_every_solid_principle():
    covered = {p for refactoring in REPO.refactorings() for p in refactoring.principles}
    assert {"SRP", "OCP", "LSP", "ISP", "DIP"} <= covered


def test_comparisons_cover_all_categories():
    covered = {CATEGORY_BY_SLUG[slug] for c in REPO.comparisons() for slug in c.patterns}
    assert covered == {"creational", "structural", "behavioral"}


@pytest.mark.parametrize("refactoring", REPO.refactorings(), ids=lambda r: r.slug)
def test_refactoring_examples_run(refactoring):
    for code in (refactoring.before, refactoring.after):
        result = run_python(code)
        assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("case", REPO.cases(), ids=lambda c: c.slug)
def test_case_code_runs(case):
    result = run_python(case.code)
    assert result.returncode == 0, result.stderr


def test_invalid_content_is_rejected(tmp_path):
    comparison = REPO.comparisons()[0].model_dump()
    comparison["criteria"][0]["values"].pop()  # one value missing in the table
    (tmp_path / "comparisons.json").write_text(json.dumps([comparison]), encoding="utf-8")
    with pytest.raises(ValidationError):
        ContentRepository(tmp_path).comparisons()


def test_uml_with_unknown_class_is_rejected(tmp_path):
    case = REPO.cases()[0].model_dump(by_alias=True)
    case["uml"]["relations"].append({"from": case["uml"]["classes"][0]["id"], "to": "ghost", "kind": "association"})
    (tmp_path / "cases.json").write_text(json.dumps([case]), encoding="utf-8")
    with pytest.raises(ValidationError):
        ContentRepository(tmp_path).cases()
