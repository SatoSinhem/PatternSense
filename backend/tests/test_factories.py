import pytest

from app.factories import (
    BehavioralCreator,
    CreationalCreator,
    StructuralCreator,
    get_creator,
    slugify,
)
from app.models import BehavioralPattern, CreationalPattern, StructuralPattern

SAMPLE = {
    "name": "  Test Pattern ",
    "category": "creational",
    "icon": "*",
    "slogan": "Slogan",
    "description": "Description",
    "uses": [" one ", "two"],
    "code": "\nprint('hi')\n",
    "life": "Life",
    "questions": [{"text": "Q?", "options": ["a", "b"], "correct": 1, "explanation": "e"}],
}


@pytest.mark.parametrize(
    ("creator", "expected"),
    [
        (CreationalCreator(), CreationalPattern),
        (StructuralCreator(), StructuralPattern),
        (BehavioralCreator(), BehavioralPattern),
    ],
)
def test_each_creator_builds_its_own_class(creator, expected):
    pattern = creator.create(SAMPLE)
    assert type(pattern) is expected
    assert pattern.category == expected.__mapper_args__["polymorphic_identity"]


def test_creator_normalises_data():
    pattern = CreationalCreator().create(SAMPLE, position=3)
    assert pattern.name == "Test Pattern"
    assert pattern.slug == "test-pattern"
    assert pattern.uses == ["one", "two"]
    assert pattern.code == "print('hi')"
    assert pattern.position == 3
    assert len(pattern.questions) == 1
    assert pattern.questions[0].correct_index == 1


def test_category_metadata_comes_from_subclass():
    pattern = StructuralCreator().create(SAMPLE)
    assert pattern.category_label == "STRUCTURAL"
    assert pattern.color == "#ff2a6d"


def test_missing_fields_are_reported():
    with pytest.raises(ValueError, match="slogan"):
        CreationalCreator().create({**SAMPLE, "slogan": ""})


def test_invalid_question_is_rejected():
    bad = {**SAMPLE, "questions": [{"text": "Q?", "options": ["a", "b"], "correct": 5}]}
    with pytest.raises(ValueError, match="out of range"):
        CreationalCreator().create(bad)


def test_get_creator():
    assert isinstance(get_creator("behavioral"), BehavioralCreator)
    with pytest.raises(ValueError):
        get_creator("unknown")


def test_slugify():
    assert slugify("Chain of Responsibility") == "chain-of-responsibility"


def test_seed_data_is_valid(raw_patterns):
    names = [p["name"] for p in raw_patterns]
    assert len(names) == len(set(names)) == 23  # all GoF patterns
    for name in ("Chain of Responsibility", "Template Method", "Mediator"):
        assert name in names
    for data in raw_patterns:
        pattern = get_creator(data["category"]).create(data)
        assert len(pattern.questions) >= 3
