"""Quiz generation and grading."""

from __future__ import annotations

from ..config import Settings
from ..events import EventBus, QuizCompleted
from ..exceptions import BadRequestError, NotFoundError
from ..models import Pattern, Question, QuizResult
from ..repositories import PatternRepository, QuestionRepository, QuizResultRepository
from ..schemas import AnswerIn, AnswerResult, QuestionOut, QuizOut, QuizResultOut


class QuizService:
    def __init__(
        self,
        patterns: PatternRepository,
        questions: QuestionRepository,
        results: QuizResultRepository,
        bus: EventBus,
        settings: Settings,
    ) -> None:
        self.patterns = patterns
        self.questions = questions
        self.results = results
        self.bus = bus
        self.settings = settings

    def _pattern_or_404(self, slug: str) -> Pattern:
        pattern = self.patterns.get_by_slug(slug)
        if pattern is None:
            raise NotFoundError(f"Pattern '{slug}' not found")
        return pattern

    def generate(
        self, pattern_slug: str | None = None, category: str | None = None, size: int | None = None
    ) -> QuizOut:
        size = size or self.settings.default_quiz_size
        pattern = self._pattern_or_404(pattern_slug) if pattern_slug else None
        picked = self.questions.pick_random(
            limit=size,
            pattern_id=pattern.id if pattern else None,
            category=None if pattern else category,
        )
        if not picked:
            raise NotFoundError("No questions found for these parameters")

        return QuizOut(
            pattern_slug=pattern.slug if pattern else None,
            pass_threshold=self.settings.pass_threshold,
            questions=[
                QuestionOut(
                    id=q.id,
                    text=q.text,
                    options=q.options,
                    pattern_slug=q.pattern.slug,
                    pattern_name=q.pattern.name,
                )
                for q in picked
            ],
        )

    def submit(self, client_id: str, pattern_slug: str | None, answers: list[AnswerIn]) -> QuizResultOut:
        pattern = self._pattern_or_404(pattern_slug) if pattern_slug else None
        questions = {q.id: q for q in self.questions.get_many([a.question_id for a in answers])}
        self._validate(answers, questions, pattern)

        graded = [self._grade(questions[a.question_id], a.selected) for a in answers]
        correct = sum(item.is_correct for item in graded)

        result = self.results.add(
            QuizResult(
                client_id=client_id,
                pattern_id=pattern.id if pattern else None,
                correct=correct,
                total=len(graded),
            )
        )

        # The quiz service does not update progress or the journal itself —
        # interested listeners react to this event (Observer).
        event = QuizCompleted(
            client_id=client_id,
            pattern_id=pattern.id if pattern else None,
            pattern_name=pattern.name if pattern else None,
            correct=correct,
            total=len(graded),
        )
        self.bus.publish(event)
        self.results.session.commit()

        return QuizResultOut(
            id=result.id,
            pattern_slug=pattern.slug if pattern else None,
            correct=correct,
            total=len(graded),
            score=event.score,
            passed=event.passed,
            answers=graded,
        )

    @staticmethod
    def _validate(answers: list[AnswerIn], questions: dict[int, Question], pattern: Pattern | None) -> None:
        missing = [a.question_id for a in answers if a.question_id not in questions]
        if missing:
            raise BadRequestError(f"Unknown question ids: {missing}")
        for answer in answers:
            question = questions[answer.question_id]
            if answer.selected >= len(question.options):
                raise BadRequestError(f"Option {answer.selected} does not exist in question {question.id}")
            if pattern is not None and question.pattern_id != pattern.id:
                raise BadRequestError(f"Question {question.id} does not belong to '{pattern.slug}'")

    @staticmethod
    def _grade(question: Question, selected: int) -> AnswerResult:
        return AnswerResult(
            question_id=question.id,
            text=question.text,
            options=question.options,
            selected=selected,
            correct_index=question.correct_index,
            is_correct=selected == question.correct_index,
            explanation=question.explanation,
            pattern_slug=question.pattern.slug,
        )
