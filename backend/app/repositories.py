"""Data access layer.

Design pattern: **Repository**.

Services never build SQL queries themselves: they ask a repository for
domain objects ("all patterns", "progress of this learner"). This keeps
SQLAlchemy details in one module (Single Responsibility), lets services
depend on a small, readable interface (Dependency Inversion) and makes the
services easy to test with an in-memory database.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from datetime import datetime
from typing import Generic, TypeVar

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from .database import Base
from .models import Activity, AuthSession, Pattern, Progress, Question, QuizResult, User

ModelT = TypeVar("ModelT", bound=Base)


class SqlAlchemyRepository(Generic[ModelT]):
    """Common CRUD operations shared by all repositories."""

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, entity_id: int) -> ModelT | None:
        return self.session.get(self.model, entity_id)

    def add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        self.session.flush()  # assigns the primary key without committing
        return entity

    def count(self) -> int:
        return self.session.scalar(select(func.count()).select_from(self.model)) or 0


class PatternRepository(SqlAlchemyRepository[Pattern]):
    model = Pattern

    def list_all(self) -> list[Pattern]:
        stmt = select(Pattern).order_by(Pattern.position, Pattern.id)
        return list(self.session.scalars(stmt))

    def get_by_slug(self, slug: str) -> Pattern | None:
        return self.session.scalar(select(Pattern).where(Pattern.slug == slug))

    def count_by_category(self) -> dict[str, int]:
        stmt = select(Pattern.category, func.count()).group_by(Pattern.category)
        return {category: total for category, total in self.session.execute(stmt)}


class QuestionRepository(SqlAlchemyRepository[Question]):
    model = Question

    def get_many(self, ids: Sequence[int]) -> list[Question]:
        stmt = select(Question).where(Question.id.in_(ids)).options(selectinload(Question.pattern))
        return list(self.session.scalars(stmt))

    def pick_random(
        self, limit: int, pattern_id: int | None = None, category: str | None = None
    ) -> list[Question]:
        stmt = select(Question).options(selectinload(Question.pattern))
        if pattern_id is not None:
            stmt = stmt.where(Question.pattern_id == pattern_id)
        if category is not None:
            stmt = stmt.join(Question.pattern).where(Pattern.category == category)
        questions = list(self.session.scalars(stmt))
        random.shuffle(questions)
        return questions[:limit]


class ProgressRepository(SqlAlchemyRepository[Progress]):
    model = Progress

    def list_for_client(self, client_id: str) -> list[Progress]:
        stmt = (
            select(Progress)
            .where(Progress.client_id == client_id)
            .options(selectinload(Progress.pattern))
            .order_by(Progress.studied_at)
        )
        return list(self.session.scalars(stmt))

    def get_for(self, client_id: str, pattern_id: int) -> Progress | None:
        stmt = select(Progress).where(
            Progress.client_id == client_id, Progress.pattern_id == pattern_id
        )
        return self.session.scalar(stmt)

    def get_or_create(self, client_id: str, pattern_id: int) -> tuple[Progress, bool]:
        existing = self.get_for(client_id, pattern_id)
        if existing is not None:
            return existing, False
        return self.add(Progress(client_id=client_id, pattern_id=pattern_id)), True

    def delete_for_client(self, client_id: str) -> None:
        self.session.execute(delete(Progress).where(Progress.client_id == client_id))


class QuizResultRepository(SqlAlchemyRepository[QuizResult]):
    model = QuizResult

    def list_for_client(self, client_id: str, limit: int | None = None) -> list[QuizResult]:
        stmt = (
            select(QuizResult)
            .where(QuizResult.client_id == client_id)
            .options(selectinload(QuizResult.pattern))
            .order_by(QuizResult.created_at.desc(), QuizResult.id.desc())
        )
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.session.scalars(stmt))

    def delete_for_client(self, client_id: str) -> None:
        self.session.execute(delete(QuizResult).where(QuizResult.client_id == client_id))


class ActivityRepository(SqlAlchemyRepository[Activity]):
    model = Activity

    def recent(self, client_id: str, limit: int = 10) -> list[Activity]:
        stmt = (
            select(Activity)
            .where(Activity.client_id == client_id)
            .order_by(Activity.created_at.desc(), Activity.id.desc())
            .limit(limit)
        )
        return list(self.session.scalars(stmt))

    def delete_for_client(self, client_id: str) -> None:
        self.session.execute(delete(Activity).where(Activity.client_id == client_id))


class UserRepository(SqlAlchemyRepository[User]):
    model = User

    def get_by_username(self, username: str) -> User | None:
        # Usernames are unique case-insensitively ("Alice" == "alice").
        return self.session.scalar(select(User).where(func.lower(User.username) == username.lower()))

    def get_by_learner_id(self, learner_id: str) -> User | None:
        return self.session.scalar(select(User).where(User.learner_id == learner_id))

    def delete(self, user: User) -> None:
        self.session.delete(user)


class SessionRepository(SqlAlchemyRepository[AuthSession]):
    model = AuthSession

    def get_active(self, token_hash: str, now: datetime) -> AuthSession | None:
        stmt = (
            select(AuthSession)
            .where(AuthSession.token_hash == token_hash, AuthSession.expires_at > now)
            .options(selectinload(AuthSession.user))
        )
        return self.session.scalar(stmt)

    def delete_by_hash(self, token_hash: str) -> None:
        self.session.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))

    def delete_expired(self, now: datetime) -> None:
        self.session.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
