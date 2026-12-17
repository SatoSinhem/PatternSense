import pytest

from app.factories import get_creator
from app.strategies import (
    CategoryFilter,
    FullTextSearch,
    FuzzySearch,
    NameSearch,
    PatternFinder,
    StatusFilter,
)
from tests.conftest import BY_CATEGORY, TOTAL


@pytest.fixture
def patterns(raw_patterns):
    result = []
    for index, data in enumerate(raw_patterns, start=1):
        pattern = get_creator(data["category"]).create(data, position=index)
        pattern.id = index  # normally assigned by the database
        result.append(pattern)
    return result


def names(patterns):
    return [p.name for p in patterns]


def test_name_search_is_case_insensitive(patterns):
    assert names(NameSearch().search(patterns, "FACTORY")) == ["Factory Method", "Abstract Factory"]


def test_name_search_ignores_description(patterns):
    assert NameSearch().search(patterns, "подписчик") == []


def test_fulltext_search_looks_into_text(patterns):
    assert "Observer" in names(FullTextSearch().search(patterns, "подписчик"))


def test_fulltext_ranks_name_matches_first(patterns):
    result = names(FullTextSearch().search(patterns, "state"))
    assert result[0] == "State"


def test_fuzzy_search_tolerates_typos(patterns):
    assert names(FuzzySearch().search(patterns, "singelton"))[0] == "Singleton"
    assert names(FuzzySearch().search(patterns, "mediatr"))[0] == "Mediator"


def test_fuzzy_search_rejects_unrelated_text(patterns):
    assert FuzzySearch().search(patterns, "qwertyuiop") == []


def test_category_filter(patterns):
    result = CategoryFilter("structural").apply(patterns)
    assert len(result) == BY_CATEGORY["structural"]
    assert {p.category for p in result} == {"structural"}


def test_status_filter(patterns):
    status = {"studied": [1, 2], "mastered": [2]}
    assert names(StatusFilter("studied", status["studied"], status["mastered"]).apply(patterns)) == [
        "Singleton",
        "Factory Method",
    ]
    assert names(StatusFilter("mastered", status["studied"], status["mastered"]).apply(patterns)) == [
        "Factory Method"
    ]
    assert len(StatusFilter("new", status["studied"], status["mastered"]).apply(patterns)) == TOTAL - 2


def test_finder_combines_filters_and_search(patterns):
    finder = PatternFinder(search=FullTextSearch(), filters=[CategoryFilter("behavioral")])
    assert names(finder.find(patterns, "method")) == ["Template Method"]


def test_finder_without_query_returns_filtered_list(patterns):
    finder = PatternFinder(search=NameSearch(), filters=[CategoryFilter("creational")])
    assert len(finder.find(patterns, "   ")) == BY_CATEGORY["creational"]


def test_strategies_are_interchangeable(patterns):
    for strategy in (NameSearch(), FullTextSearch(), FuzzySearch()):
        assert "Singleton" in names(PatternFinder(search=strategy).find(patterns, "singleton"))
