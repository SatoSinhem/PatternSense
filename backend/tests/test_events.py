from app.events import (
    ActivityLogListener,
    EventBus,
    PatternMastered,
    PatternStudied,
    ProgressReset,
    QuizCompleted,
    build_event_bus,
)
from app.repositories import ActivityRepository, PatternRepository, ProgressRepository

CLIENT = "00000000-0000-4000-8000-000000000002"


def test_bus_notifies_only_subscribers_of_event_type():
    bus = EventBus()
    received = []
    bus.subscribe(PatternStudied, received.append)

    studied = PatternStudied(CLIENT, 1, "Singleton")
    bus.publish(studied)
    bus.publish(ProgressReset(CLIENT))

    assert received == [studied]


def test_unsubscribe():
    bus = EventBus()
    received = []
    bus.subscribe(ProgressReset, received.append)
    bus.unsubscribe(ProgressReset, received.append)
    bus.publish(ProgressReset(CLIENT))
    assert received == []


def test_several_observers_receive_the_same_event():
    bus = EventBus()
    first, second = [], []
    bus.subscribe(ProgressReset, first.append)
    bus.subscribe(ProgressReset, second.append)
    bus.publish(ProgressReset(CLIENT))
    assert len(first) == len(second) == 1


def test_quiz_score_and_pass_flag():
    assert QuizCompleted(CLIENT, 1, "X", correct=3, total=3).passed
    assert not QuizCompleted(CLIENT, 1, "X", correct=1, total=3).passed
    assert QuizCompleted(CLIENT, 1, "X", correct=0, total=0).score == 0


def _singleton(session):
    return PatternRepository(session).get_by_slug("singleton")


def test_passed_quiz_marks_pattern_as_mastered(session):
    bus = build_event_bus(session)
    mastered = []
    bus.subscribe(PatternMastered, mastered.append)
    pattern = _singleton(session)

    bus.publish(QuizCompleted(CLIENT, pattern.id, pattern.name, correct=3, total=3))

    record = ProgressRepository(session).get_for(CLIENT, pattern.id)
    assert record.best_score == 1.0
    assert record.mastered_at is not None
    assert len(mastered) == 1


def test_failed_quiz_keeps_best_score_without_mastery(session):
    bus = build_event_bus(session)
    pattern = _singleton(session)

    bus.publish(QuizCompleted(CLIENT, pattern.id, pattern.name, correct=2, total=3))
    bus.publish(QuizCompleted(CLIENT, pattern.id, pattern.name, correct=1, total=3))

    record = ProgressRepository(session).get_for(CLIENT, pattern.id)
    assert round(record.best_score, 2) == 0.67
    assert record.mastered_at is None


def test_mastered_event_is_published_only_once(session):
    bus = build_event_bus(session)
    mastered = []
    bus.subscribe(PatternMastered, mastered.append)
    pattern = _singleton(session)

    for _ in range(2):
        bus.publish(QuizCompleted(CLIENT, pattern.id, pattern.name, correct=3, total=3))

    assert len(mastered) == 1


def test_mixed_quiz_does_not_change_progress(session):
    bus = build_event_bus(session)
    bus.publish(QuizCompleted(CLIENT, None, None, correct=5, total=5))
    assert ProgressRepository(session).list_for_client(CLIENT) == []


def test_activity_log_writes_journal(session):
    bus = build_event_bus(session)
    pattern = _singleton(session)

    bus.publish(PatternStudied(CLIENT, pattern.id, pattern.name))
    bus.publish(QuizCompleted(CLIENT, pattern.id, pattern.name, correct=3, total=3))
    session.flush()

    kinds = [a.kind for a in ActivityRepository(session).recent(CLIENT)]
    assert sorted(kinds) == ["mastered", "quiz", "studied"]


def test_progress_reset_clears_journal(session):
    activities = ActivityRepository(session)
    listener = ActivityLogListener(activities)
    listener.on_pattern_studied(PatternStudied(CLIENT, 1, "Singleton"))
    assert activities.recent(CLIENT)

    listener.on_progress_reset(ProgressReset(CLIENT))
    assert activities.recent(CLIENT) == []
