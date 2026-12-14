"""Use cases of the pattern catalogue."""

from __future__ import annotations

from ..exceptions import NotFoundError
from ..models import CATEGORY_MODELS, Pattern
from ..repositories import PatternRepository, ProgressRepository
from ..schemas import CategoryInfo, PatternDetail
from ..strategies import SEARCH_STRATEGIES, CategoryFilter, FilterStrategy, PatternFinder, StatusFilter


class PatternService:
    def __init__(self, patterns: PatternRepository, progress: ProgressRepository) -> None:
        self.patterns = patterns
        self.progress = progress

    def search(
        self,
        query: str = "",
        mode: str = "fulltext",
        category: str | None = None,
        status: str | None = None,
        client_id: str | None = None,
    ) -> list[Pattern]:
        filters: list[FilterStrategy] = []
        if category:
            filters.append(CategoryFilter(category))
        if status:
            filters.append(self._status_filter(status, client_id))

        finder = PatternFinder(search=SEARCH_STRATEGIES[mode], filters=filters)
        return finder.find(self.patterns.list_all(), query)

    def _status_filter(self, status: str, client_id: str | None) -> StatusFilter:
        records = self.progress.list_for_client(client_id) if client_id else []
        studied = [r.pattern_id for r in records]
        mastered = [r.pattern_id for r in records if r.mastered_at is not None]
        return StatusFilter(status, studied, mastered)

    def get(self, slug: str) -> PatternDetail:
        pattern = self.patterns.get_by_slug(slug)
        if pattern is None:
            raise NotFoundError(f"Pattern '{slug}' not found")
        detail = PatternDetail.model_validate(pattern, from_attributes=True)
        detail.question_count = len(pattern.questions)
        return detail

    def categories(self) -> list[CategoryInfo]:
        totals = self.patterns.count_by_category()
        result = []
        for key, model in CATEGORY_MODELS.items():
            result.append(
                CategoryInfo(
                    key=key,
                    label=model.CATEGORY_LABEL,
                    color=model.CATEGORY_COLOR,
                    purpose=model.CATEGORY_PURPOSE,
                    total=totals.get(key, 0),
                )
            )
        return result
