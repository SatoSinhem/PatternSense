"""Learning progress of an anonymous learner."""

from __future__ import annotations

from ..events import EventBus, PatternStudied, ProgressReset
from ..exceptions import NotFoundError
from ..repositories import PatternRepository, ProgressRepository, QuizResultRepository
from ..schemas import ProgressItem, ProgressOut


class ProgressService:
    def __init__(
        self,
        patterns: PatternRepository,
        progress: ProgressRepository,
        results: QuizResultRepository,
        bus: EventBus,
    ) -> None:
        self.patterns = patterns
        self.progress = progress
        self.results = results
        self.bus = bus

    def get(self, client_id: str) -> ProgressOut:
        records = self.progress.list_for_client(client_id)
        return ProgressOut(
            total_patterns=self.patterns.count(),
            studied=len(records),
            mastered=sum(r.mastered_at is not None for r in records),
            items=[
                ProgressItem(
                    pattern_slug=r.pattern.slug,
                    pattern_name=r.pattern.name,
                    studied_at=r.studied_at,
                    best_score=r.best_score,
                    mastered=r.mastered_at is not None,
                )
                for r in records
            ],
        )

    def mark_studied(self, client_id: str, slug: str) -> ProgressOut:
        pattern = self.patterns.get_by_slug(slug)
        if pattern is None:
            raise NotFoundError(f"Pattern '{slug}' not found")

        _, created = self.progress.get_or_create(client_id, pattern.id)
        if created:  # repeated clicks on the same card are not new events
            self.bus.publish(PatternStudied(client_id, pattern.id, pattern.name))
        self.progress.session.commit()
        return self.get(client_id)

    def reset(self, client_id: str) -> ProgressOut:
        self.progress.delete_for_client(client_id)
        self.results.delete_for_client(client_id)
        self.bus.publish(ProgressReset(client_id))
        self.progress.session.commit()
        return self.get(client_id)
