"""Accounts: registration, login, sessions and account deletion.

Design pattern: **Facade**.

Signing a user in involves several subsystems: the user and session
repositories, the password hasher (an Adapter over ``hashlib``), the
brute-force throttle, token generation and the progress tables that
belong to the learner. The API layer should not orchestrate all of them.

``AccountFacade`` offers a handful of use-case methods — ``register``,
``login``, ``logout``, ``authenticate``, ``delete_account`` — and hides the
order of the steps and the security details behind them. Routers stay
thin, and the security rules live in exactly one place.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import Settings
from ..exceptions import BadRequestError, ConflictError, TooManyRequestsError, UnauthorizedError
from ..models import AuthSession, User
from ..repositories import (
    ActivityRepository,
    ProgressRepository,
    QuizResultRepository,
    SessionRepository,
    UserRepository,
)
from ..security import LoginThrottle, PasswordHasher, hash_token, new_session_token

USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
PASSWORD_MIN, PASSWORD_MAX = 8, 128

# One message for "no such user" and "wrong password": the API must not
# reveal which usernames exist (protection against user enumeration).
INVALID_CREDENTIALS = "Неверное имя пользователя или пароль"


@dataclass(frozen=True)
class SignedIn:
    """Result of a successful registration or login."""

    user: User
    token: str
    expires_at: datetime


class AccountFacade:
    def __init__(
        self,
        session: Session,
        users: UserRepository,
        sessions: SessionRepository,
        hasher: PasswordHasher,
        throttle: LoginThrottle,
        settings: Settings,
    ) -> None:
        self._db = session
        self._users = users
        self._sessions = sessions
        self._hasher = hasher
        self._throttle = throttle
        self._settings = settings

    # ------------------------------------------------------------ use cases

    def register(self, username: str, password: str, guest_id: str | None = None) -> SignedIn:
        """Create an account and sign in.

        If the visitor already studied as a guest, the guest id becomes the
        account's learner id, so the progress made before registration is
        kept. A guest id that already belongs to an account is not reused.
        """
        self._validate_credentials(username, password)
        if self._users.get_by_username(username) is not None:
            raise ConflictError("Это имя пользователя уже занято")

        learner_id = guest_id
        if learner_id is None or self._users.get_by_learner_id(learner_id) is not None:
            learner_id = str(uuid.uuid4())

        try:
            user = self._users.add(
                User(username=username, password_hash=self._hasher.hash(password), learner_id=learner_id)
            )
        except IntegrityError as exc:  # two simultaneous registrations
            self._db.rollback()
            raise ConflictError("Это имя пользователя уже занято") from exc
        return self._open_session(user)

    def login(self, username: str, password: str, client_address: str) -> SignedIn:
        key = f"{username.lower()}|{client_address}"
        wait = self._throttle.retry_after(key)
        if wait:
            raise TooManyRequestsError(
                f"Слишком много неудачных попыток. Повторите через {wait} с.", retry_after=wait
            )

        user = self._users.get_by_username(username)
        if user is None:
            # Verifying against a real hash keeps the response time the same
            # for existing and unknown usernames.
            self._hasher.verify(password, self._dummy_hash())
            self._throttle.register_failure(key)
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not self._hasher.verify(password, user.password_hash):
            self._throttle.register_failure(key)
            raise UnauthorizedError(INVALID_CREDENTIALS)

        self._throttle.reset(key)
        if self._hasher.needs_rehash(user.password_hash):
            user.password_hash = self._hasher.hash(password)
        return self._open_session(user)

    def authenticate(self, token: str | None) -> User | None:
        """User of a valid, non-expired session token, otherwise ``None``."""
        if not token:
            return None
        record = self._sessions.get_active(hash_token(token), _now())
        return record.user if record else None

    def logout(self, token: str | None) -> None:
        if token:
            self._sessions.delete_by_hash(hash_token(token))
            self._db.commit()

    def delete_account(self, user: User, password: str) -> None:
        """Remove the account and every record linked to the learner.

        Implements the data subject's right to have personal data deleted
        (Law of the Republic of Kazakhstan No. 94-V "On Personal Data and
        Their Protection"). The password is asked again as confirmation.
        """
        if not self._hasher.verify(password, user.password_hash):
            raise UnauthorizedError("Неверный пароль")
        learner_id = user.learner_id
        ProgressRepository(self._db).delete_for_client(learner_id)
        QuizResultRepository(self._db).delete_for_client(learner_id)
        ActivityRepository(self._db).delete_for_client(learner_id)
        self._users.delete(user)
        self._db.commit()

    def is_claimed(self, learner_id: str) -> bool:
        """True when a learner id belongs to an account (not to a guest)."""
        return self._users.get_by_learner_id(learner_id) is not None

    # -------------------------------------------------------------- helpers

    _dummy_hashes: dict[tuple[int, int], str] = {}

    def _dummy_hash(self) -> str:
        key = id(type(self._hasher)), getattr(self._hasher, "iterations", 0)
        if key not in self._dummy_hashes:
            self._dummy_hashes[key] = self._hasher.hash(uuid.uuid4().hex)
        return self._dummy_hashes[key]

    @staticmethod
    def _validate_credentials(username: str, password: str) -> None:
        if not USERNAME_RE.fullmatch(username):
            raise BadRequestError("Имя: 3–20 символов, латиница, цифры, «_» или «-»")
        if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
            raise BadRequestError(f"Пароль: от {PASSWORD_MIN} до {PASSWORD_MAX} символов")
        if password.lower() == username.lower():
            raise BadRequestError("Пароль не должен совпадать с именем пользователя")

    def _open_session(self, user: User) -> SignedIn:
        now = _now()
        self._sessions.delete_expired(now)
        token = new_session_token()
        expires_at = now + timedelta(hours=self._settings.session_ttl_hours)
        self._sessions.add(AuthSession(token_hash=hash_token(token), user=user, expires_at=expires_at))
        self._db.commit()
        return SignedIn(user=user, token=token, expires_at=expires_at)


def _now() -> datetime:
    return datetime.now(UTC)
