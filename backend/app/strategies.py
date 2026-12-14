"""Searching and filtering the catalogue.

Design pattern: **Strategy**.

The catalogue supports three search modes (by name, full text, fuzzy with
typo tolerance) and several filters (category, learning status). Each
algorithm is a separate class with a common interface, and
``PatternFinder`` (the *context*) just runs whatever strategies it was
given. The API picks the strategy from the ``mode`` query parameter, so a
new search mode is one new class plus one line in ``SEARCH_STRATEGIES`` —
no ``if mode == ...`` chains in the service.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from difflib import SequenceMatcher

from .models import Pattern

# --------------------------------------------------------------------- search


class SearchStrategy(ABC):
    """Returns the patterns that match ``query``, best matches first."""

    @abstractmethod
    def search(self, patterns: list[Pattern], query: str) -> list[Pattern]: ...


class NameSearch(SearchStrategy):
    """Case-insensitive substring search in the pattern name only."""

    def search(self, patterns: list[Pattern], query: str) -> list[Pattern]:
        needle = query.casefold()
        return [p for p in patterns if needle in p.name.casefold()]


class FullTextSearch(SearchStrategy):
    """Substring search in name, slogan, description, use cases and category.

    Matches in the name are ranked above matches in the text.
    """

    def search(self, patterns: list[Pattern], query: str) -> list[Pattern]:
        needle = query.casefold()
        in_name, in_text = [], []
        for pattern in patterns:
            if needle in pattern.name.casefold():
                in_name.append(pattern)
            elif needle in self._text_of(pattern):
                in_text.append(pattern)
        return in_name + in_text

    @staticmethod
    def _text_of(pattern: Pattern) -> str:
        parts = [pattern.slogan, pattern.description, pattern.category_label, *pattern.uses]
        return " ".join(parts).casefold()


class FuzzySearch(SearchStrategy):
    """Typo-tolerant search: "singelton" still finds Singleton.

    Uses ``difflib.SequenceMatcher`` from the standard library and compares
    the query with the whole name and with every word of the name.
    """

    def __init__(self, threshold: float = 0.6) -> None:
        self.threshold = threshold

    def search(self, patterns: list[Pattern], query: str) -> list[Pattern]:
        needle = query.casefold()
        scored = [(self.similarity(needle, p.name.casefold()), p) for p in patterns]
        matches = [(score, p) for score, p in scored if score >= self.threshold]
        matches.sort(key=lambda item: item[0], reverse=True)
        return [p for _, p in matches]

    @staticmethod
    def similarity(query: str, name: str) -> float:
        if query in name:
            return 1.0
        candidates = [name, *name.split()]
        return max(SequenceMatcher(None, query, candidate).ratio() for candidate in candidates)


SEARCH_STRATEGIES: dict[str, SearchStrategy] = {
    "name": NameSearch(),
    "fulltext": FullTextSearch(),
    "fuzzy": FuzzySearch(),
}

# -------------------------------------------------------------------- filters


class FilterStrategy(ABC):
    """Keeps only the patterns that satisfy a condition."""

    @abstractmethod
    def apply(self, patterns: list[Pattern]) -> list[Pattern]: ...


class CategoryFilter(FilterStrategy):
    def __init__(self, category: str) -> None:
        self.category = category

    def apply(self, patterns: list[Pattern]) -> list[Pattern]:
        return [p for p in patterns if p.category == self.category]


class StatusFilter(FilterStrategy):
    """Filters by the learner's progress: ``new``, ``studied`` or ``mastered``."""

    def __init__(self, status: str, studied_ids: Iterable[int], mastered_ids: Iterable[int]) -> None:
        self.status = status
        self.studied_ids = set(studied_ids)
        self.mastered_ids = set(mastered_ids)

    def apply(self, patterns: list[Pattern]) -> list[Pattern]:
        if self.status == "new":
            return [p for p in patterns if p.id not in self.studied_ids]
        if self.status == "studied":
            return [p for p in patterns if p.id in self.studied_ids]
        if self.status == "mastered":
            return [p for p in patterns if p.id in self.mastered_ids]
        raise ValueError(f"Unknown status filter: {self.status!r}")


# -------------------------------------------------------------------- context


class PatternFinder:
    """Context object: applies the filters, then the search strategy."""

    def __init__(
        self, search: SearchStrategy | None = None, filters: Iterable[FilterStrategy] = ()
    ) -> None:
        self.search_strategy = search
        self.filters = list(filters)

    def find(self, patterns: list[Pattern], query: str = "") -> list[Pattern]:
        result = list(patterns)
        for strategy in self.filters:
            result = strategy.apply(result)
        query = query.strip()
        if query and self.search_strategy is not None:
            result = self.search_strategy.search(result, query)
        return result
