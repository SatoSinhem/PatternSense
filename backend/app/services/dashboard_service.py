"""Aggregated statistics for the dashboard page."""

from __future__ import annotations

from ..config import Settings
from ..models import CATEGORY_MODELS
from ..repositories import (
    ActivityRepository,
    PatternRepository,
    ProgressRepository,
    QuizResultRepository,
)
from ..schemas import (
    ActivityOut,
    CategoryStats,
    DashboardOut,
    QuizHistoryItem,
    Recommendation,
)


class DashboardService:
    HISTORY_SIZE = 10

    def __init__(
        self,
        patterns: PatternRepository,
        progress: ProgressRepository,
        results: QuizResultRepository,
        activities: ActivityRepository,
        settings: Settings,
    ) -> None:
        self.patterns = patterns
        self.progress = progress
        self.results = results
        self.activities = activities
        self.settings = settings

    def build(self, client_id: str) -> DashboardOut:
        all_patterns = self.patterns.list_all()
        records = {r.pattern_id: r for r in self.progress.list_for_client(client_id)}
        mastered_ids = {pid for pid, r in records.items() if r.mastered_at is not None}
        results = self.results.list_for_client(client_id)

        scores = [r.score for r in results]
        threshold = self.settings.pass_threshold

        categories = []
        for key, model in CATEGORY_MODELS.items():
            in_category = [p for p in all_patterns if p.category == key]
            categories.append(
                CategoryStats(
                    key=key,
                    label=model.CATEGORY_LABEL,
                    color=model.CATEGORY_COLOR,
                    total=len(in_category),
                    studied=sum(p.id in records for p in in_category),
                    mastered=sum(p.id in mastered_ids for p in in_category),
                )
            )

        total = len(all_patterns)
        return DashboardOut(
            total_patterns=total,
            studied=len(records),
            mastered=len(mastered_ids),
            completion=len(mastered_ids) / total if total else 0.0,
            pass_threshold=threshold,
            quiz_attempts=len(results),
            quizzes_passed=sum(score >= threshold for score in scores),
            average_score=sum(scores) / len(scores) if scores else 0.0,
            best_score=max(scores, default=0.0),
            categories=categories,
            history=[
                QuizHistoryItem(
                    id=r.id,
                    pattern_slug=r.pattern.slug if r.pattern else None,
                    pattern_name=r.pattern.name if r.pattern else "Смешанный тест",
                    correct=r.correct,
                    total=r.total,
                    score=r.score,
                    passed=r.score >= threshold,
                    created_at=r.created_at,
                )
                for r in results[: self.HISTORY_SIZE]
            ],
            activity=[ActivityOut.model_validate(a) for a in self.activities.recent(client_id)],
            recommendation=self._recommend(all_patterns, records, mastered_ids),
        )

    @staticmethod
    def _recommend(all_patterns, records, mastered_ids) -> Recommendation | None:
        """Suggest the next step: first open a new pattern, then pass its quiz."""
        for pattern in all_patterns:
            if pattern.id not in records:
                return Recommendation(
                    slug=pattern.slug, name=pattern.name, action="study", reason="Ещё не изучен"
                )
        for pattern in all_patterns:
            if pattern.id not in mastered_ids:
                return Recommendation(
                    slug=pattern.slug, name=pattern.name, action="quiz", reason="Тест ещё не пройден"
                )
        return None
