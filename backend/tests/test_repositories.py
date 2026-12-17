from app.models import CreationalPattern
from app.repositories import PatternRepository, ProgressRepository, QuestionRepository
from tests.conftest import BY_CATEGORY, QUESTIONS_BY_CATEGORY, TOTAL

CLIENT = "00000000-0000-4000-8000-000000000001"


def test_list_all_keeps_catalogue_order(session):
    patterns = PatternRepository(session).list_all()
    assert len(patterns) == TOTAL
    assert patterns[0].name == "Singleton"
    assert [p.position for p in patterns] == sorted(p.position for p in patterns)


def test_get_by_slug_returns_category_subclass(session):
    repo = PatternRepository(session)
    assert isinstance(repo.get_by_slug("singleton"), CreationalPattern)
    assert repo.get_by_slug("missing") is None


def test_count_by_category(session):
    assert PatternRepository(session).count_by_category() == BY_CATEGORY


def test_get_or_create_is_idempotent(session):
    pattern = PatternRepository(session).get_by_slug("builder")
    repo = ProgressRepository(session)

    first, created = repo.get_or_create(CLIENT, pattern.id)
    second, created_again = repo.get_or_create(CLIENT, pattern.id)

    assert created is True
    assert created_again is False
    assert first.id == second.id
    assert len(repo.list_for_client(CLIENT)) == 1


def test_pick_random_respects_filters(session):
    pattern = PatternRepository(session).get_by_slug("mediator")
    questions = QuestionRepository(session).pick_random(limit=10, pattern_id=pattern.id)
    assert len(questions) == 3
    assert {q.pattern_id for q in questions} == {pattern.id}

    structural = QuestionRepository(session).pick_random(limit=50, category="structural")
    assert len(structural) == QUESTIONS_BY_CATEGORY["structural"]
    assert {q.pattern.category for q in structural} == {"structural"}


def test_pick_random_limits_size(session):
    assert len(QuestionRepository(session).pick_random(limit=4)) == 4
