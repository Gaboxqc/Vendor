"""Accounts, passwords and login sessions. Passwords are hashed with Argon2. The browser holds a
random token; the database keeps only its SHA-256, so a copy of the database cannot log anyone in.
Sessions live in the database so that disabling an account ends its access at once (decision 006).
"""

import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.models import Account, LoginSession

SESSION_LIFE = timedelta(days=30)
MIN_PASSWORD = 8
USERNAME = re.compile(r"[a-z0-9._-]{1,50}")

_hasher = PasswordHasher()
# Checked when the username does not exist, so a wrong user takes as long as a wrong password.
_NOBODY = _hasher.hash(secrets.token_urlsafe(16))


class AccountError(ValueError):
    """A username or password that cannot be used."""


@dataclass(frozen=True)
class SignedIn:
    """The account of the session that made the request. Never taken from the request itself."""

    id: int
    username: str
    is_admin: bool
    money_usd: Decimal | None


def clean_username(username: str) -> str:
    return username.strip().lower()


def hash_password(password: str) -> str:
    if len(password) < MIN_PASSWORD:
        raise AccountError(f"The password needs at least {MIN_PASSWORD} characters.")
    return _hasher.hash(password)


def password_is_right(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_account(
    engine: Engine, username: str, password: str, now: datetime, is_admin: bool = False
) -> int:
    """Add an account and return its id."""
    name = clean_username(username)
    if not USERNAME.fullmatch(name):
        raise AccountError(
            "The username needs 1 to 50 letters, digits, dots, dashes or underscores."
        )
    password_hash = hash_password(password)
    with Session(engine) as session:
        if session.scalar(select(Account.id).where(Account.username == name)) is not None:
            raise AccountError(f"There is already an account called {name}.")
        account = Account(username=name, password_hash=password_hash, is_admin=is_admin,
                          disabled=False, money_usd=None, failed_logins=0, created=now)
        session.add(account)
        session.commit()
        return account.id


def log_in(engine: Engine, username: str, password: str, now: datetime) -> str | None:
    """Start a session and return its token, or None for a wrong user, a wrong password or a
    disabled account, all alike. Expired sessions are cleared on the way."""
    with Session(engine) as session:
        account = session.scalars(
            select(Account).where(Account.username == clean_username(username))
        ).first()
        if account is None:
            password_is_right(_NOBODY, password)
            return None
        if not password_is_right(account.password_hash, password) or account.disabled:
            return None
        if _hasher.check_needs_rehash(account.password_hash):
            account.password_hash = _hasher.hash(password)
        session.execute(delete(LoginSession).where(LoginSession.expires <= now))
        token = secrets.token_urlsafe(32)
        session.add(LoginSession(token_hash=token_hash(token), account_id=account.id,
                                 expires=now + SESSION_LIFE))
        session.commit()
        return token


def log_out(engine: Engine, token: str) -> None:
    with Session(engine) as session:
        session.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))
        session.commit()


def signed_in(engine: Engine, token: str, now: datetime) -> SignedIn | None:
    """The account of a live session, or None if the token is unknown, expired or its account is
    disabled."""
    with Session(engine) as session:
        account = session.scalars(
            select(Account)
            .join(LoginSession, LoginSession.account_id == Account.id)
            .where(LoginSession.token_hash == token_hash(token), LoginSession.expires > now,
                   Account.disabled.is_(False))
        ).first()
        if account is None:
            return None
        return SignedIn(id=account.id, username=account.username, is_admin=account.is_admin,
                        money_usd=account.money_usd)
