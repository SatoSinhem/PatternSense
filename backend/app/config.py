"""Application configuration.

Design pattern: **Singleton**.

The whole application must read its settings from one place: the database
URL, the quiz pass threshold and the CORS origins have to be identical for
the API layer, the services and the event listeners. ``Settings`` therefore
guarantees that only one instance exists per process. The values are read
from environment variables once, when the instance is first created.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # .../backend
PROJECT_DIR = BASE_DIR.parent  # repository root


class SingletonMeta(type):
    """Metaclass that returns the same instance on every call.

    A lock makes the first creation thread-safe: uvicorn may handle
    requests in several threads, and two of them must not create two
    different configurations at the same time.
    """

    _instances: dict[type, object] = {}
    _lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                # Double-checked locking: another thread may have created
                # the instance while we were waiting for the lock.
                if cls not in cls._instances:
                    cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

    def reset(cls) -> None:
        """Forget the instance (used by tests to re-read the environment)."""
        with cls._lock:
            cls._instances.pop(cls, None)


class Settings(metaclass=SingletonMeta):
    """Single source of configuration for the backend."""

    def __init__(self) -> None:
        self.app_name: str = "PatternSense API"
        self.version: str = "2.0.0"
        self.database_url: str = os.getenv(
            "PATTERNSENSE_DB_URL",
            f"sqlite:///{BASE_DIR / 'patternsense.db'}",
        )
        self.frontend_dir: Path = Path(
            os.getenv("PATTERNSENSE_FRONTEND_DIR", PROJECT_DIR / "frontend")
        )
        # A quiz is "passed" when at least this share of answers is correct.
        self.pass_threshold: float = float(os.getenv("PATTERNSENSE_PASS_THRESHOLD", "0.7"))
        self.default_quiz_size: int = int(os.getenv("PATTERNSENSE_QUIZ_SIZE", "5"))
        self.max_quiz_size: int = 20
        self.cors_origins: list[str] = [
            origin.strip()
            for origin in os.getenv("PATTERNSENSE_CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ]

        # Accounts. PBKDF2 iterations follow OWASP; tests may lower them.
        self.password_iterations: int = int(os.getenv("PATTERNSENSE_PASSWORD_ITERATIONS", "210000"))
        self.session_cookie: str = "ps_session"
        self.session_ttl_hours: int = int(os.getenv("PATTERNSENSE_SESSION_TTL_HOURS", "168"))
        # Set to "1" behind HTTPS so the browser never sends the cookie over HTTP.
        self.cookie_secure: bool = os.getenv("PATTERNSENSE_COOKIE_SECURE", "0") == "1"
        self.login_max_attempts: int = 5
        self.login_window_seconds: int = 300

        if not 0 < self.pass_threshold <= 1:
            raise ValueError("PATTERNSENSE_PASS_THRESHOLD must be in (0, 1]")


def get_settings() -> Settings:
    """FastAPI dependency / helper that returns the shared settings."""
    return Settings()
