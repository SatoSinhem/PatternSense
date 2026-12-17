"""Account endpoints. All the logic lives in ``AccountFacade``.

The session token travels only in an ``HttpOnly`` cookie: JavaScript on
the page cannot read it, so an XSS bug cannot steal the session, and
``SameSite=Strict`` stops other sites from sending requests with it.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from ..dependencies import Accounts, AppSettings, CurrentUser, OptionalClientId, SessionToken, SignedInUser
from ..schemas import CredentialsIn, ErrorOut, PasswordConfirmIn, UserOut
from ..services.account_service import SignedIn

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_cookie(response: Response, signed_in: SignedIn, settings: AppSettings) -> None:
    response.set_cookie(
        settings.session_cookie,
        signed_in.token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/api",
    )


def _clear_cookie(response: Response, settings: AppSettings) -> None:
    response.delete_cookie(
        settings.session_cookie, path="/api", httponly=True, secure=settings.cookie_secure, samesite="strict"
    )


@router.post(
    "/register",
    response_model=UserOut,
    status_code=201,
    responses={400: {"model": ErrorOut}, 409: {"model": ErrorOut}},
    summary="Create an account (keeps the guest progress of X-Client-Id)",
)
def register(
    payload: CredentialsIn,
    response: Response,
    accounts: Accounts,
    settings: AppSettings,
    client_id: OptionalClientId = None,
):
    guest_id = client_id if client_id and not accounts.is_claimed(client_id) else None
    signed_in = accounts.register(payload.username, payload.password, guest_id)
    _set_cookie(response, signed_in, settings)
    return signed_in.user


@router.post(
    "/login",
    response_model=UserOut,
    responses={401: {"model": ErrorOut}, 429: {"model": ErrorOut}},
    summary="Sign in and receive the session cookie",
)
def login(payload: CredentialsIn, request: Request, response: Response, accounts: Accounts, settings: AppSettings):
    address = request.client.host if request.client else "unknown"
    signed_in = accounts.login(payload.username, payload.password, address)
    _set_cookie(response, signed_in, settings)
    return signed_in.user


@router.post("/logout", status_code=204, summary="End the current session")
def logout(token: SessionToken, accounts: Accounts, settings: AppSettings):
    accounts.logout(token)
    response = Response(status_code=204)
    _clear_cookie(response, settings)
    return response


@router.get("/me", response_model=UserOut | None, summary="Current account, or null for a guest")
def me(user: CurrentUser):
    return user


@router.delete(
    "/me",
    status_code=204,
    responses={401: {"model": ErrorOut}},
    summary="Delete the account and all learning data",
)
def delete_me(payload: PasswordConfirmIn, user: SignedInUser, accounts: Accounts, settings: AppSettings):
    accounts.delete_account(user, payload.password)
    response = Response(status_code=204)
    _clear_cookie(response, settings)
    return response
