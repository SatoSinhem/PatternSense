"""Unit tests of the password hashing Adapter and the login throttle."""

from __future__ import annotations

import pytest

from app.security import LoginThrottle, PasswordHasher, Pbkdf2PasswordHasher, hash_token, new_session_token


@pytest.fixture
def hasher() -> Pbkdf2PasswordHasher:
    return Pbkdf2PasswordHasher(iterations=1000)


def test_hasher_implements_target_interface(hasher):
    assert isinstance(hasher, PasswordHasher)


def test_hash_is_salted_and_self_describing(hasher):
    first, second = hasher.hash("correct horse"), hasher.hash("correct horse")
    assert first != second  # a new random salt every time
    algorithm, iterations, salt, digest = first.split("$")
    assert (algorithm, iterations) == ("pbkdf2_sha512", "1000")
    assert "correct horse" not in first


def test_verify_accepts_only_the_right_password(hasher):
    stored = hasher.hash("s3cret-pass")
    assert hasher.verify("s3cret-pass", stored)
    assert not hasher.verify("s3cret-Pass", stored)


@pytest.mark.parametrize("broken", ["", "plain-text", "md5$1$a$b", "pbkdf2_sha512$x$y$z"])
def test_verify_rejects_malformed_values(hasher, broken):
    assert not hasher.verify("anything", broken)


def test_needs_rehash_after_raising_iterations(hasher):
    stored = hasher.hash("password1")
    assert not hasher.needs_rehash(stored)
    stronger = Pbkdf2PasswordHasher(iterations=2000)
    assert stronger.needs_rehash(stored)
    assert stronger.verify("password1", stored)  # old hashes keep working


def test_session_tokens_are_random_and_stored_hashed():
    token = new_session_token()
    assert token != new_session_token() and len(token) >= 40
    assert hash_token(token) != token and len(hash_token(token)) == 64


def test_throttle_blocks_after_limit_and_expires():
    now = [0.0]
    throttle = LoginThrottle(max_attempts=3, window_seconds=60, clock=lambda: now[0])
    for _ in range(3):
        assert throttle.retry_after("alice|ip") == 0
        throttle.register_failure("alice|ip")
    assert throttle.retry_after("alice|ip") > 0
    assert throttle.retry_after("bob|ip") == 0  # other keys are not affected
    now[0] = 61
    assert throttle.retry_after("alice|ip") == 0
