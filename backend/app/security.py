"""Password hashing, session tokens and brute-force protection.

Design pattern: **Adapter**.

``hashlib.pbkdf2_hmac`` is a low-level function: it works with bytes, does
not generate salts, does not remember its parameters and knows nothing
about constant-time comparison. The rest of the application needs a much
simpler contract — "hash this password", "does this password match the
stored value?", "is this hash outdated?" — described by ``PasswordHasher``.

``Pbkdf2PasswordHasher`` adapts the standard-library function to that
contract. ``AccountFacade`` depends only on the interface (DIP), so the
algorithm can be replaced (for example by an Argon2 adapter) without
touching the account logic, and tests can use a cheaper configuration.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
from abc import ABC, abstractmethod
from collections import deque


class PasswordHasher(ABC):
    """Target interface expected by the account logic."""

    @abstractmethod
    def hash(self, password: str) -> str:
        """Return a self-describing string that is safe to store."""

    @abstractmethod
    def verify(self, password: str, encoded: str) -> bool:
        """Check a password against a stored value in constant time."""

    @abstractmethod
    def needs_rehash(self, encoded: str) -> bool:
        """True when the stored value uses weaker parameters than now."""


class Pbkdf2PasswordHasher(PasswordHasher):
    """Adapter: PBKDF2-HMAC-SHA512 from ``hashlib`` behind ``PasswordHasher``.

    Stored format: ``pbkdf2_sha512$<iterations>$<salt>$<hash>`` (base64).
    Every password gets its own random 16-byte salt, and the iteration
    count is stored with the hash, so it can be raised later without
    invalidating existing accounts (see ``needs_rehash``). The default of
    210 000 iterations follows the OWASP Password Storage Cheat Sheet.
    """

    algorithm = "pbkdf2_sha512"
    salt_bytes = 16

    def __init__(self, iterations: int = 210_000) -> None:
        if iterations < 1:
            raise ValueError("iterations must be positive")
        self.iterations = iterations

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(self.salt_bytes)
        digest = self._derive(password, salt, self.iterations)
        return "$".join((self.algorithm, str(self.iterations), _b64(salt), _b64(digest)))

    def verify(self, password: str, encoded: str) -> bool:
        parsed = self._parse(encoded)
        if parsed is None:
            return False
        iterations, salt, expected = parsed
        actual = self._derive(password, salt, iterations)
        return hmac.compare_digest(actual, expected)

    def needs_rehash(self, encoded: str) -> bool:
        parsed = self._parse(encoded)
        return parsed is None or parsed[0] < self.iterations

    @staticmethod
    def _derive(password: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac("sha512", password.encode("utf-8"), salt, iterations)

    def _parse(self, encoded: str) -> tuple[int, bytes, bytes] | None:
        try:
            algorithm, iterations, salt, digest = encoded.split("$")
            if algorithm != self.algorithm:
                return None
            return int(iterations), _unb64(salt), _unb64(digest)
        except (ValueError, TypeError):
            return None


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


# ------------------------------------------------------------ session tokens


def new_session_token() -> str:
    """Random token for the session cookie (256 bits of entropy)."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Only a SHA-256 digest of the token is stored in the database.

    A leaked database therefore does not contain usable session cookies.
    A fast hash is enough here: the token is random, not a weak password.
    """
    return hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()


# -------------------------------------------------------- brute-force guard


class LoginThrottle:
    """Limits failed login attempts per key (username + client address).

    Kept in memory on purpose: the project runs as a single process and
    must not depend on Redis or other infrastructure. After a restart the
    counters start from zero, which is acceptable for this threat model.
    """

    def __init__(self, max_attempts: int = 5, window_seconds: float = 300.0, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str) -> deque[float]:
        now = self._clock()
        attempts = self._failures.setdefault(key, deque())
        while attempts and now - attempts[0] >= self.window_seconds:
            attempts.popleft()
        return attempts

    def retry_after(self, key: str) -> int:
        """Seconds until the next attempt is allowed (0 = allowed now)."""
        with self._lock:
            attempts = self._recent(key)
            if len(attempts) < self.max_attempts:
                return 0
            return max(1, int(self.window_seconds - (self._clock() - attempts[0])) + 1)

    def register_failure(self, key: str) -> None:
        with self._lock:
            self._recent(key).append(self._clock())

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._failures.clear()
            else:
                self._failures.pop(key, None)
