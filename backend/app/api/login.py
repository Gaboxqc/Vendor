"""`POST /api/login`, `POST /api/logout` and `GET /api/me`. `current_account` is what every private
endpoint depends on: no live session, no answer but 401."""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Cookie, Depends, Response
from pydantic import BaseModel
from sqlalchemy import Engine

from app import accounts
from app.accounts import SignedIn
from app.api import ApiError, get_clock, get_engine, public_url

COOKIE = "vendor_session"


def cookie_path() -> str:
    """Behind the personal site the cookie stays under /vendor, so the other apps on that domain
    never receive it."""
    url = public_url()
    return (urlsplit(url).path or "/") if url else "/"


public = APIRouter()
private = APIRouter()


def current_account(
    engine: Annotated[Engine, Depends(get_engine)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    vendor_session: Annotated[str | None, Cookie()] = None,
) -> SignedIn:
    account = accounts.signed_in(engine, vendor_session, clock()) if vendor_session else None
    if account is None:
        raise ApiError(401, "not_logged_in", "Log in first.")
    return account


class Credentials(BaseModel):
    username: str
    password: str


class Me(BaseModel):
    username: str
    is_admin: bool
    money_usd: str | None


def me_of(account: SignedIn) -> Me:
    money = f"{account.money_usd:.2f}" if account.money_usd is not None else None
    return Me(username=account.username, is_admin=account.is_admin, money_usd=money)


@public.post("/login")
def login(
    credentials: Credentials,
    response: Response,
    engine: Annotated[Engine, Depends(get_engine)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> Me:
    """Start a session. A wrong user and a wrong password get the same answer."""
    now = clock()
    token = accounts.log_in(engine, credentials.username, credentials.password, now)
    account = accounts.signed_in(engine, token, now) if token else None
    if token is None or account is None:
        raise ApiError(401, "wrong_login", "The username or the password is wrong.")
    response.set_cookie(
        COOKIE, token, max_age=int(accounts.SESSION_LIFE.total_seconds()), path=cookie_path(),
        secure=True, httponly=True, samesite="lax",
    )
    return me_of(account)


@private.post("/logout", status_code=204)
def logout(
    response: Response,
    engine: Annotated[Engine, Depends(get_engine)],
    vendor_session: Annotated[str | None, Cookie()] = None,
) -> None:
    """End this browser's session. `current_account` has already checked it."""
    if vendor_session:
        accounts.log_out(engine, vendor_session)
    response.delete_cookie(COOKIE, path=cookie_path(), secure=True, httponly=True, samesite="lax")


@private.get("/me")
def get_me(account: Annotated[SignedIn, Depends(current_account)]) -> Me:
    """Who is logged in. Changing money or password arrives in task 17."""
    return me_of(account)
