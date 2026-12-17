"""FastAPI dependencies: wiring of repositories and services per request."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .database import get_db
from .events import EventBus, build_event_bus
from .exceptions import UnauthorizedError
from .models import User
from .repositories import (
    ActivityRepository,
    PatternRepository,
    ProgressRepository,
    QuestionRepository,
    QuizResultRepository,
    SessionRepository,
    UserRepository,
)
from .security import LoginThrottle, Pbkdf2PasswordHasher
from .services.account_service import AccountFacade
from .services.dashboard_service import DashboardService
from .services.pattern_service import PatternService
from .services.progress_service import ProgressService
from .services.quiz_service import QuizService

UUID_PATTERN = r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"

DbSession = Annotated[Session, Depends(get_db)]

# The frontend generates a random UUID once and stores it in localStorage.
# It identifies an anonymous (guest) learner without any registration.
OptionalClientId = Annotated[
    str | None,
    Header(alias="X-Client-Id", pattern=UUID_PATTERN, description="Anonymous learner id (UUID)"),
]


AppSettings = Annotated[Settings, Depends(get_settings)]

# One throttle per process: failed attempts must be counted across requests.
_login_throttle: LoginThrottle | None = None


def get_login_throttle(settings: AppSettings) -> LoginThrottle:
    global _login_throttle
    if _login_throttle is None:
        _login_throttle = LoginThrottle(settings.login_max_attempts, settings.login_window_seconds)
    return _login_throttle


def get_account_facade(
    db: DbSession,
    settings: AppSettings,
    throttle: Annotated[LoginThrottle, Depends(get_login_throttle)],
) -> AccountFacade:
    return AccountFacade(
        db,
        UserRepository(db),
        SessionRepository(db),
        Pbkdf2PasswordHasher(settings.password_iterations),
        throttle,
        settings,
    )


Accounts = Annotated[AccountFacade, Depends(get_account_facade)]


def session_token(request: Request, settings: AppSettings) -> str | None:
    return request.cookies.get(settings.session_cookie)


SessionToken = Annotated[str | None, Depends(session_token)]


def get_current_user(accounts: Accounts, token: SessionToken) -> User | None:
    return accounts.authenticate(token)


CurrentUser = Annotated[User | None, Depends(get_current_user)]


def require_user(user: CurrentUser) -> User:
    if user is None:
        raise UnauthorizedError("Требуется вход в аккаунт")
    return user


SignedInUser = Annotated[User, Depends(require_user)]


def resolve_learner(
    user: CurrentUser, accounts: Accounts, client_id: OptionalClientId = None
) -> str | None:
    """Whose progress does this request read or change?

    * a signed-in user -> the learner id of the account (cookie session);
    * a guest -> the anonymous id from the ``X-Client-Id`` header.

    An id that belongs to an account is accepted only with that account's
    session: knowing someone's learner id is not enough to see their data.
    """
    if user is not None:
        return user.learner_id
    if client_id is not None and accounts.is_claimed(client_id):
        raise UnauthorizedError("Этот прогресс принадлежит аккаунту — войдите, чтобы продолжить")
    return client_id


def require_learner(learner: Annotated[str | None, Depends(resolve_learner)]) -> str:
    if learner is None:
        raise UnauthorizedError("Нужен заголовок X-Client-Id или вход в аккаунт")
    return learner


Learner = Annotated[str, Depends(require_learner)]
OptionalLearner = Annotated[str | None, Depends(resolve_learner)]


def get_pattern_service(db: DbSession) -> PatternService:
    return PatternService(PatternRepository(db), ProgressRepository(db))


def get_event_bus(db: DbSession) -> EventBus:
    return build_event_bus(db)


Bus = Annotated[EventBus, Depends(get_event_bus)]


def get_quiz_service(db: DbSession, bus: Bus, settings: AppSettings) -> QuizService:
    return QuizService(
        PatternRepository(db), QuestionRepository(db), QuizResultRepository(db), bus, settings
    )


def get_progress_service(db: DbSession, bus: Bus) -> ProgressService:
    return ProgressService(
        PatternRepository(db), ProgressRepository(db), QuizResultRepository(db), bus
    )


def get_dashboard_service(db: DbSession, settings: AppSettings) -> DashboardService:
    return DashboardService(
        PatternRepository(db),
        ProgressRepository(db),
        QuizResultRepository(db),
        ActivityRepository(db),
        settings,
    )
