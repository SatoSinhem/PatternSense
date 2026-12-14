"""Domain events and their listeners.

Design pattern: **Observer**.

When a learner finishes a quiz, several independent things must happen:
the result affects progress (best score, "mastered" mark) and an entry is
written to the learning journal shown on the dashboard. ``QuizService``
should not know about any of that — it only grades answers and publishes
``QuizCompleted``. Listeners subscribe to the events they care about, so a
new reaction (an achievement, an e-mail, statistics) is a new listener,
not a change in the quiz code.

``EventBus`` is the *subject*; listeners are the *observers*. Handlers run
synchronously inside the same database transaction as the request, so the
quiz result and the progress update are saved together or not at all.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TypeVar

from sqlalchemy.orm import Session

from .config import get_settings
from .models import Activity
from .repositories import ActivityRepository, ProgressRepository

# --------------------------------------------------------------------- events


@dataclass(frozen=True)
class Event:
    client_id: str


@dataclass(frozen=True)
class PatternStudied(Event):
    pattern_id: int
    pattern_name: str


@dataclass(frozen=True)
class QuizCompleted(Event):
    pattern_id: int | None  # None for a mixed quiz
    pattern_name: str | None
    correct: int
    total: int

    @property
    def score(self) -> float:
        return self.correct / self.total if self.total else 0.0

    @property
    def passed(self) -> bool:
        return self.score >= get_settings().pass_threshold


@dataclass(frozen=True)
class PatternMastered(Event):
    pattern_id: int
    pattern_name: str


@dataclass(frozen=True)
class ProgressReset(Event):
    pass


# ----------------------------------------------------------------------- bus

E = TypeVar("E", bound=Event)
Handler = Callable[[E], None]


class EventBus:
    """Keeps subscribers per event type and notifies them on ``publish``."""

    def __init__(self) -> None:
        self._subscribers: dict[type[Event], list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: type[E], handler: Handler) -> None:
        self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: type[E], handler: Handler) -> None:
        self._subscribers[event_type].remove(handler)

    def publish(self, event: Event) -> None:
        for handler in list(self._subscribers[type(event)]):
            handler(event)


# ----------------------------------------------------------------- listeners


class ProgressListener:
    """Updates learning progress after a quiz on a specific pattern."""

    def __init__(self, progress: ProgressRepository, bus: EventBus) -> None:
        self.progress = progress
        self.bus = bus

    def on_quiz_completed(self, event: QuizCompleted) -> None:
        # A mixed quiz touches every pattern only with one or two questions,
        # which is not enough to call a pattern "mastered".
        if event.pattern_id is None:
            return

        record, _ = self.progress.get_or_create(event.client_id, event.pattern_id)
        record.best_score = max(record.best_score, event.score)

        if event.passed and record.mastered_at is None:
            record.mastered_at = datetime.now(UTC)
            self.bus.publish(PatternMastered(event.client_id, event.pattern_id, event.pattern_name or ""))


class ActivityLogListener:
    """Writes a human-readable learning journal for the dashboard."""

    def __init__(self, activities: ActivityRepository) -> None:
        self.activities = activities

    def _log(self, client_id: str, kind: str, message: str) -> None:
        self.activities.add(Activity(client_id=client_id, kind=kind, message=message))

    def on_pattern_studied(self, event: PatternStudied) -> None:
        self._log(event.client_id, "studied", f"Открыт паттерн {event.pattern_name}")

    def on_quiz_completed(self, event: QuizCompleted) -> None:
        title = event.pattern_name or "смешанный тест"
        verdict = "пройден" if event.passed else "не пройден"
        self._log(
            event.client_id,
            "quiz",
            f"Тест «{title}»: {event.correct}/{event.total} — {verdict}",
        )

    def on_pattern_mastered(self, event: PatternMastered) -> None:
        self._log(event.client_id, "mastered", f"Паттерн {event.pattern_name} освоен")

    def on_progress_reset(self, event: ProgressReset) -> None:
        self.activities.delete_for_client(event.client_id)


def build_event_bus(session: Session) -> EventBus:
    """Creates a bus for one request and subscribes all listeners to it."""
    bus = EventBus()

    progress_listener = ProgressListener(ProgressRepository(session), bus)
    activity_listener = ActivityLogListener(ActivityRepository(session))

    # Order matters only for the journal: the quiz entry is written before
    # the "mastered" entry that the progress listener may publish.
    bus.subscribe(QuizCompleted, activity_listener.on_quiz_completed)
    bus.subscribe(QuizCompleted, progress_listener.on_quiz_completed)
    bus.subscribe(PatternStudied, activity_listener.on_pattern_studied)
    bus.subscribe(PatternMastered, activity_listener.on_pattern_mastered)
    bus.subscribe(ProgressReset, activity_listener.on_progress_reset)
    return bus
