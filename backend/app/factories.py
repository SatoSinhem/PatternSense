"""Creation of pattern objects.

Design pattern: **Factory Method**.

The seed data is a list of plain dictionaries. Each category is stored as
its own ORM class (``CreationalPattern``, ``StructuralPattern``,
``BehavioralPattern``), so code that loads the data must decide which
class to instantiate. Instead of an ``if/elif`` chain spread over the
code, every category has its own *creator*: the base class contains the
shared algorithm (validation, normalisation, building the questions), and
subclasses only override the factory method ``make_pattern``.

Adding a fourth category means adding one ORM subclass and one creator;
the seeding code does not change (Open/Closed Principle).
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Any

from .models import BehavioralPattern, CreationalPattern, Pattern, Question, StructuralPattern

REQUIRED_FIELDS = ("name", "category", "icon", "slogan", "description", "uses", "code", "life")


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class PatternCreator(ABC):
    """Creator: builds a fully initialised pattern from raw data."""

    @abstractmethod
    def make_pattern(self, **fields: Any) -> Pattern:
        """Factory method: return an instance of the category's ORM class."""

    def create(self, data: dict[str, Any], position: int = 0) -> Pattern:
        missing = [field for field in REQUIRED_FIELDS if not data.get(field)]
        if missing:
            raise ValueError(f"Pattern data is missing fields: {', '.join(missing)}")

        pattern = self.make_pattern(
            slug=data.get("slug") or slugify(data["name"]),
            name=data["name"].strip(),
            icon=data["icon"],
            slogan=data["slogan"].strip(),
            description=data["description"].strip(),
            uses=[use.strip() for use in data["uses"]],
            code=data["code"].strip("\n"),
            life=data["life"].strip(),
            position=position,
            analysis=self._make_analysis(data.get("analysis")),
        )
        pattern.questions = [self._make_question(q) for q in data.get("questions", [])]
        return pattern

    @staticmethod
    def _make_analysis(raw: dict[str, Any] | None) -> dict[str, Any]:
        raw = raw or {}
        return {
            "pros": list(raw.get("pros", [])),
            "cons": list(raw.get("cons", [])),
            "alternatives": raw.get("alternatives", ""),
            "related": list(raw.get("related", [])),
        }

    @staticmethod
    def _make_question(raw: dict[str, Any]) -> Question:
        options = raw["options"]
        if len(options) < 2:
            raise ValueError(f"Question needs at least two options: {raw['text']!r}")
        if not 0 <= raw["correct"] < len(options):
            raise ValueError(f"Correct index out of range: {raw['text']!r}")
        return Question(
            text=raw["text"],
            options=options,
            correct_index=raw["correct"],
            explanation=raw.get("explanation", ""),
        )


class CreationalCreator(PatternCreator):
    def make_pattern(self, **fields: Any) -> Pattern:
        return CreationalPattern(**fields)


class StructuralCreator(PatternCreator):
    def make_pattern(self, **fields: Any) -> Pattern:
        return StructuralPattern(**fields)


class BehavioralCreator(PatternCreator):
    def make_pattern(self, **fields: Any) -> Pattern:
        return BehavioralPattern(**fields)


CREATORS: dict[str, PatternCreator] = {
    "creational": CreationalCreator(),
    "structural": StructuralCreator(),
    "behavioral": BehavioralCreator(),
}


def get_creator(category: str) -> PatternCreator:
    try:
        return CREATORS[category]
    except KeyError:
        raise ValueError(f"Unknown pattern category: {category!r}") from None
