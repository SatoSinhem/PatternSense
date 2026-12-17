"""ORM models.

Patterns use *single-table inheritance*: every pattern is stored in the
``patterns`` table, and the ``category`` column decides which Python class
represents a row (``CreationalPattern``, ``StructuralPattern`` or
``BehavioralPattern``). Category-specific data such as the label, the neon
colour and the purpose of the group lives in the subclass, not in the
database and not in the frontend.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Pattern(Base):
    __tablename__ = "patterns"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    category: Mapped[str] = mapped_column(String(20), index=True)
    icon: Mapped[str] = mapped_column(String(16))
    slogan: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    uses: Mapped[list[str]] = mapped_column(JSON, default=list)
    code: Mapped[str] = mapped_column(Text)
    life: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0)
    # Advantages, limitations, alternatives and related patterns (slugs).
    analysis: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    questions: Mapped[list[Question]] = relationship(
        back_populates="pattern", cascade="all, delete-orphan", order_by="Question.id"
    )

    __mapper_args__ = {"polymorphic_on": "category", "polymorphic_identity": "pattern"}

    # Overridden by the category subclasses.
    CATEGORY_LABEL = "PATTERN"
    CATEGORY_COLOR = "#ffffff"
    CATEGORY_PURPOSE = ""

    @property
    def category_label(self) -> str:
        return self.CATEGORY_LABEL

    @property
    def color(self) -> str:
        return self.CATEGORY_COLOR

    @property
    def category_purpose(self) -> str:
        return self.CATEGORY_PURPOSE

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.slug}>"


class CreationalPattern(Pattern):
    __mapper_args__ = {"polymorphic_identity": "creational"}
    CATEGORY_LABEL = "CREATIONAL"
    CATEGORY_COLOR = "#05d9e8"
    CATEGORY_PURPOSE = "Отвечают за гибкое создание объектов."


class StructuralPattern(Pattern):
    __mapper_args__ = {"polymorphic_identity": "structural"}
    CATEGORY_LABEL = "STRUCTURAL"
    CATEGORY_COLOR = "#ff2a6d"
    CATEGORY_PURPOSE = "Описывают, как собирать классы и объекты в большие структуры."


class BehavioralPattern(Pattern):
    __mapper_args__ = {"polymorphic_identity": "behavioral"}
    CATEGORY_LABEL = "BEHAVIORAL"
    CATEGORY_COLOR = "#b026ff"
    CATEGORY_PURPOSE = "Распределяют обязанности и организуют взаимодействие объектов."


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    pattern_id: Mapped[int] = mapped_column(ForeignKey("patterns.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)
    options: Mapped[list[str]] = mapped_column(JSON)
    correct_index: Mapped[int] = mapped_column(Integer)
    explanation: Mapped[str] = mapped_column(Text, default="")

    pattern: Mapped[Pattern] = relationship(back_populates="questions")


class Progress(Base):
    """Per-learner state of one pattern: opened (studied) and quiz mastery."""

    __tablename__ = "progress"
    __table_args__ = (UniqueConstraint("client_id", "pattern_id", name="uq_progress_client_pattern"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[str] = mapped_column(String(36), index=True)
    pattern_id: Mapped[int] = mapped_column(ForeignKey("patterns.id", ondelete="CASCADE"))
    studied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    best_score: Mapped[float] = mapped_column(default=0.0)  # 0..1
    mastered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pattern: Mapped[Pattern] = relationship()


class QuizResult(Base):
    __tablename__ = "quiz_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[str] = mapped_column(String(36), index=True)
    # NULL means a mixed quiz over several patterns.
    pattern_id: Mapped[int | None] = mapped_column(
        ForeignKey("patterns.id", ondelete="SET NULL"), nullable=True
    )
    correct: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    pattern: Mapped[Pattern | None] = relationship()

    @property
    def score(self) -> float:
        return self.correct / self.total if self.total else 0.0


class Activity(Base):
    """Learning journal shown on the dashboard; written by an event listener."""

    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[str] = mapped_column(String(36), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    message: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class User(Base):
    """Registered learner.

    Only the data needed to sign in is stored: a username and a password
    hash (never the password itself). ``learner_id`` links the account to
    the progress tables, which are keyed by the same id as guest progress.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    learner_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    sessions: Mapped[list[AuthSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class AuthSession(Base):
    """Server-side login session; the cookie holds the token, the table its hash."""

    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="sessions")


CATEGORY_MODELS: dict[str, type[Pattern]] = {
    "creational": CreationalPattern,
    "structural": StructuralPattern,
    "behavioral": BehavioralPattern,
}
