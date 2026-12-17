"""Account API: registration, login, sessions and protection of user data."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.database import SessionLocal
from app.models import AuthSession, User

PASSWORD = "Str0ng-pass!"


def unique_name() -> str:
    return f"u{uuid.uuid4().hex[:10]}"


def register(browser, username=None, password=PASSWORD, headers=None):
    username = username or unique_name()
    response = browser.post(
        "/api/auth/register", json={"username": username, "password": password}, headers=headers or {}
    )
    return username, response


def test_register_sets_httponly_cookie_and_hides_secrets(browser):
    username, response = register(browser)
    assert response.status_code == 201
    assert response.json()["username"] == username
    assert set(response.json()) == {"username", "created_at"}
    cookie = response.headers["set-cookie"].lower()
    assert "ps_session=" in cookie and "httponly" in cookie and "samesite=strict" in cookie
    assert browser.get("/api/auth/me").json()["username"] == username


def test_password_is_stored_only_as_a_hash(browser):
    username, _ = register(browser)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username))
        assert PASSWORD not in user.password_hash
        assert user.password_hash.startswith("pbkdf2_sha512$")
        token = browser.cookies.get("ps_session")
        stored = db.scalars(select(AuthSession.token_hash).where(AuthSession.user_id == user.id)).all()
        assert token not in stored and len(stored) == 1


def test_register_validation(browser):
    assert register(browser, username="ab")[1].status_code == 400
    assert register(browser, username="bad name!")[1].status_code == 400
    assert register(browser, password="short")[1].status_code == 400
    assert register(browser, username="samesame1", password="samesame1")[1].status_code == 400
    assert browser.post("/api/auth/register", json={"username": "x"}).status_code == 422


def test_username_is_unique_case_insensitively(browser):
    username, _ = register(browser)
    assert register(browser, username=username.upper())[1].status_code == 409


def test_login_logout_cycle(browser):
    username, _ = register(browser)
    browser.post("/api/auth/logout")
    assert browser.get("/api/auth/me").json() is None

    response = browser.post("/api/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    assert browser.get("/api/auth/me").json()["username"] == username


def test_login_errors_do_not_reveal_existing_users(browser):
    username, _ = register(browser)
    browser.post("/api/auth/logout")
    wrong_password = browser.post("/api/auth/login", json={"username": username, "password": "nope-nope"})
    unknown_user = browser.post("/api/auth/login", json={"username": unique_name(), "password": "nope-nope"})
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_login_is_throttled_after_repeated_failures(browser):
    username, _ = register(browser)
    browser.post("/api/auth/logout")
    for _ in range(5):
        browser.post("/api/auth/login", json={"username": username, "password": "wrong-pass"})
    blocked = browser.post("/api/auth/login", json={"username": username, "password": PASSWORD})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_forged_cookie_is_ignored(browser):
    browser.cookies.set("ps_session", "forged-token", path="/api")
    assert browser.get("/api/auth/me").json() is None


def test_registration_keeps_guest_progress(browser, headers):
    browser.post("/api/progress/singleton", headers=headers)
    register(browser, headers=headers)
    # The account now owns the progress, even without the header.
    progress = browser.get("/api/progress").json()
    assert [item["pattern_slug"] for item in progress["items"]] == ["singleton"]


def test_claimed_learner_id_needs_the_session(browser, client, headers):
    browser.post("/api/progress/builder", headers=headers)
    register(browser, headers=headers)
    # Knowing the id is not enough: without the cookie the data is closed.
    response = client.get("/api/progress", headers=headers)
    assert response.status_code == 401


def test_session_overrides_guest_header(browser, headers):
    register(browser)
    browser.post("/api/progress/proxy")
    other_guest = {"X-Client-Id": str(uuid.uuid4())}
    progress = browser.get("/api/progress", headers=other_guest).json()
    assert progress["studied"] == 1


def test_learner_identity_is_required(client):
    response = client.get("/api/progress")
    assert response.status_code == 401


def test_delete_account_removes_all_data(browser):
    username, _ = register(browser)
    browser.post("/api/progress/facade")
    assert browser.request("DELETE", "/api/auth/me", json={"password": "wrong-pass"}).status_code == 401

    assert browser.request("DELETE", "/api/auth/me", json={"password": PASSWORD}).status_code == 204
    assert browser.get("/api/auth/me").json() is None
    with SessionLocal() as db:
        assert db.scalar(select(User).where(User.username == username)) is None
    login = browser.post("/api/auth/login", json={"username": username, "password": PASSWORD})
    assert login.status_code == 401


def test_delete_account_requires_login(browser):
    assert browser.request("DELETE", "/api/auth/me", json={"password": PASSWORD}).status_code == 401
