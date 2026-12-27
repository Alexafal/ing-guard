"""Account and session logic: create user, sign in, sign out.

All public functions commit their own changes and use the caller's database
session. Error messages are safe to show to users and never include secrets.
"""

from __future__ import annotations

import re
from datetime import timedelta
from functools import lru_cache
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import SESSION_TTL_DAYS
from .models import User, UserSession, as_utc, utcnow
from .security import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    hash_password,
    hash_session_token,
    new_session_token,
    password_needs_rehash,
    verify_password,
)

EMAIL_MAX_LENGTH = 254
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_SESSION_TOKEN_MAX_LENGTH = 200


class AccountError(Exception):
    """Base class for account errors. Messages are safe to show."""


class InvalidEmailError(AccountError):
    pass


class InvalidPasswordError(AccountError):
    pass


class EmailTakenError(AccountError):
    pass


class InvalidCredentialsError(AccountError):
    """Wrong email or wrong password. One message for both cases."""


MESSAGE_INVALID_EMAIL = "Enter a valid email address."
MESSAGE_INVALID_PASSWORD = (
    f"Password must be {PASSWORD_MIN_LENGTH} to {PASSWORD_MAX_LENGTH} characters."
)
MESSAGE_EMAIL_TAKEN = "An account with this email already exists."
MESSAGE_INVALID_CREDENTIALS = "Wrong email or password."
MESSAGE_WRONG_PASSWORD = "Wrong password."


def normalize_email(email: str) -> str:
    """Trim and lowercase an email, then validate it."""
    if not isinstance(email, str):
        raise InvalidEmailError(MESSAGE_INVALID_EMAIL)
    cleaned = email.strip().lower()
    if (
        not cleaned
        or len(cleaned) > EMAIL_MAX_LENGTH
        or any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned)
        or not _EMAIL_RE.match(cleaned)
        or len(cleaned.split("@", 1)[0]) > 64
    ):
        raise InvalidEmailError(MESSAGE_INVALID_EMAIL)
    return cleaned


def validate_password(password: str) -> None:
    if not isinstance(password, str):
        raise InvalidPasswordError(MESSAGE_INVALID_PASSWORD)
    if not (PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH):
        raise InvalidPasswordError(MESSAGE_INVALID_PASSWORD)
    if not password.strip():
        raise InvalidPasswordError(MESSAGE_INVALID_PASSWORD)


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    """A real hash used when an email is unknown, to even out timing."""
    return hash_password(new_session_token())


def create_user(db: Session, email: str, password: str) -> User:
    """Create a new user. Stores only the email and the password hash."""
    cleaned = normalize_email(email)
    validate_password(password)
    existing = db.scalar(select(User).where(User.email == cleaned))
    if existing is not None:
        raise EmailTakenError(MESSAGE_EMAIL_TAKEN)
    user = User(email=cleaned, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Another request created the same email at the same time.
        db.rollback()
        raise EmailTakenError(MESSAGE_EMAIL_TAKEN)
    return user


def _add_session(db: Session, user: User, ttl_days: Optional[int]) -> str:
    if ttl_days is None:
        ttl_days = SESSION_TTL_DAYS
    if not isinstance(ttl_days, int) or ttl_days < 1:
        raise ValueError("ttl_days must be a positive integer")
    token = new_session_token()
    now = utcnow()
    db.add(
        UserSession(
            token_hash=hash_session_token(token),
            user_id=user.id,
            created_at=now,
            expires_at=now + timedelta(days=ttl_days),
        )
    )
    return token


def create_session(db: Session, user: User, ttl_days: Optional[int] = None) -> str:
    """Start a session for a user and return the raw token for the cookie."""
    token = _add_session(db, user, ttl_days)
    db.commit()
    return token


def sign_in(
    db: Session, email: str, password: str, ttl_days: Optional[int] = None,
) -> tuple[User, str]:
    """Check email and password, then start a session.

    Raises InvalidCredentialsError for every failure (unknown email, wrong
    password, bad input) so the message never says if an email exists.
    """
    try:
        cleaned = normalize_email(email)
    except InvalidEmailError:
        verify_password(_dummy_hash(), password if isinstance(password, str) else "")
        raise InvalidCredentialsError(MESSAGE_INVALID_CREDENTIALS)

    if not isinstance(password, str) or not password or len(password) > PASSWORD_MAX_LENGTH:
        verify_password(_dummy_hash(), "")
        raise InvalidCredentialsError(MESSAGE_INVALID_CREDENTIALS)

    user = db.scalar(select(User).where(User.email == cleaned))
    if user is None:
        verify_password(_dummy_hash(), password)
        raise InvalidCredentialsError(MESSAGE_INVALID_CREDENTIALS)

    if not verify_password(user.password_hash, password):
        raise InvalidCredentialsError(MESSAGE_INVALID_CREDENTIALS)

    # Upgrade weak settings on a successful sign-in.
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)

    token = _add_session(db, user, ttl_days)
    db.commit()
    return user, token


def get_session_user(db: Session, token: str) -> Optional[User]:
    """Return the signed-in user for a token, or None.

    Expired sessions are deleted and return None. Naive datetimes from
    SQLite are treated as UTC (see as_utc).
    """
    if (
        not isinstance(token, str)
        or not token
        or len(token) > _SESSION_TOKEN_MAX_LENGTH
    ):
        return None
    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == hash_session_token(token)
        )
    )
    if session is None:
        return None
    if as_utc(session.expires_at) <= utcnow():
        db.delete(session)
        db.commit()
        return None
    return session.user


def sign_out(db: Session, token: str) -> bool:
    """Delete the session for a token. True if a session was removed."""
    if not isinstance(token, str) or not token:
        return False
    result = db.execute(
        delete(UserSession).where(
            UserSession.token_hash == hash_session_token(token)
        )
    )
    db.commit()
    return (result.rowcount or 0) > 0


def purge_expired_sessions(db: Session, user: Optional[User] = None) -> int:
    """Delete expired sessions (for one user, or all). Returns the count."""
    now = utcnow()
    # SQLite stores datetimes as naive UTC text, so compare in Python by
    # loading only the ids and expiry values.
    query = select(UserSession.id, UserSession.expires_at)
    if user is not None:
        query = query.where(UserSession.user_id == user.id)
    rows = db.execute(query).all()
    expired_ids = [
        row.id for row in rows if as_utc(row.expires_at) <= now
    ]
    if not expired_ids:
        return 0
    db.execute(
        delete(UserSession).where(UserSession.id.in_(expired_ids))
    )
    db.commit()
    return len(expired_ids)


def export_account_data(db: Session, user_id: str) -> Optional[dict]:
    """Return the stored account data for a user as a plain dict.

    Includes only the email and the account creation time. Never includes
    the password hash or session tokens. Returns None when the user is gone.
    """
    if not isinstance(user_id, str) or not user_id:
        return None
    user = db.get(User, user_id)
    if user is None:
        return None
    return {
        "format": "ing_guard_account_export",
        "version": 1,
        "exported_at": utcnow().isoformat(),
        "account": {
            "email": user.email,
            "created_at": as_utc(user.created_at).isoformat(),
        },
    }


def delete_account(db: Session, user_id: str, password: str) -> None:
    """Delete a user and all their sessions, after checking the password.

    Raises InvalidCredentialsError when the user does not exist or the
    password is wrong.
    """
    user = db.get(User, user_id) if isinstance(user_id, str) and user_id else None
    if user is None:
        verify_password(
            _dummy_hash(), password if isinstance(password, str) else ""
        )
        raise InvalidCredentialsError(MESSAGE_WRONG_PASSWORD)
    if (
        not isinstance(password, str)
        or not password
        or len(password) > PASSWORD_MAX_LENGTH
        or not verify_password(user.password_hash, password)
    ):
        raise InvalidCredentialsError(MESSAGE_WRONG_PASSWORD)
    # ON DELETE CASCADE removes sessions. Delete them here too so this works
    # even when a database does not enforce foreign keys.
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    db.delete(user)
    db.commit()
