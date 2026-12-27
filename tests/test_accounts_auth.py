"""Tests for password hashing, account creation, and sessions."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select

from web import accounts
from web.accounts import (
    EmailTakenError,
    InvalidCredentialsError,
    InvalidEmailError,
    InvalidPasswordError,
)
from web.db import create_engine_for, make_session_factory
from web.models import User, UserSession, as_utc, utcnow
from web.security import (
    hash_password,
    hash_session_token,
    new_session_token,
    verify_password,
)

ROOT = Path(__file__).resolve().parent.parent
PASSWORD = "correct horse battery staple"


@pytest.fixture()
def db(tmp_path):
    url = f"sqlite:///{tmp_path / 'auth.sqlite'}"
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    engine = create_engine_for(url)
    session = make_session_factory(engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


# --- password hashing -------------------------------------------------

def test_hash_is_argon2id_and_not_plaintext():
    hashed = hash_password(PASSWORD)
    assert hashed.startswith("$argon2id$")
    assert PASSWORD not in hashed
    assert hashed != hash_password(PASSWORD)  # unique salt


def test_verify_password_accepts_correct_and_rejects_wrong():
    hashed = hash_password(PASSWORD)
    assert verify_password(hashed, PASSWORD) is True
    assert verify_password(hashed, PASSWORD + "x") is False
    assert verify_password(hashed, "") is False


def test_verify_password_handles_bad_hashes_and_long_input():
    assert verify_password("not-a-hash", PASSWORD) is False
    assert verify_password("", PASSWORD) is False
    assert verify_password(None, PASSWORD) is False  # type: ignore[arg-type]
    hashed = hash_password(PASSWORD)
    assert verify_password(hashed, "x" * 500) is False
    assert verify_password(hashed, None) is False  # type: ignore[arg-type]


def test_session_tokens_are_random_and_hashed():
    first = new_session_token()
    second = new_session_token()
    assert first != second
    assert len(first) >= 40
    digest = hash_session_token(first)
    assert len(digest) == 64
    assert first not in digest


# --- create user ------------------------------------------------------

def test_create_user_normalizes_email_and_stores_hash(db):
    user = accounts.create_user(db, "  Person@Example.COM ", PASSWORD)
    assert user.email == "person@example.com"
    assert user.id
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash
    assert accounts.create_user.__doc__  # keep docs present
    stored = db.get(User, user.id)
    assert stored is not None
    assert stored.created_at is not None


def test_create_user_rejects_duplicate_email(db):
    accounts.create_user(db, "one@example.com", PASSWORD)
    with pytest.raises(EmailTakenError):
        accounts.create_user(db, "ONE@example.com", PASSWORD)


@pytest.mark.parametrize(
    "email",
    ["", "   ", "no-at-sign", "a@b", "a b@example.com", "a@@example.com",
     "a@example.com\nbcc@example.com", "x" * 250 + "@example.com"],
)
def test_create_user_rejects_invalid_email(db, email):
    with pytest.raises(InvalidEmailError):
        accounts.create_user(db, email, PASSWORD)


@pytest.mark.parametrize(
    "password",
    ["", "short", " " * 20, "a" * 9, "a" * 129, None],
)
def test_create_user_rejects_invalid_password(db, password):
    with pytest.raises(InvalidPasswordError):
        accounts.create_user(db, "ok@example.com", password)


# --- sign in / sessions -----------------------------------------------

def test_sign_in_creates_session_with_hashed_token(db):
    user = accounts.create_user(db, "one@example.com", PASSWORD)
    signed_in, token = accounts.sign_in(db, " ONE@example.com ", PASSWORD)
    assert signed_in.id == user.id
    assert token and len(token) >= 40

    row = db.scalar(select(UserSession).where(UserSession.user_id == user.id))
    assert row is not None
    assert row.token_hash == hash_session_token(token)
    assert token != row.token_hash
    assert as_utc(row.expires_at) > utcnow()


def test_sign_in_rejects_bad_credentials_with_same_error(db):
    accounts.create_user(db, "one@example.com", PASSWORD)
    messages = []
    for email, password in [
        ("one@example.com", "wrong password!!"),
        ("nobody@example.com", PASSWORD),
        ("not-an-email", PASSWORD),
        ("one@example.com", ""),
        ("one@example.com", "x" * 200),
    ]:
        with pytest.raises(InvalidCredentialsError) as exc:
            accounts.sign_in(db, email, password)
        messages.append(str(exc.value))
    assert len(set(messages)) == 1
    assert messages[0] == accounts.MESSAGE_INVALID_CREDENTIALS


def test_sign_in_rejects_wrong_password(db):
    accounts.create_user(db, "one@example.com", PASSWORD)
    with pytest.raises(InvalidCredentialsError):
        accounts.sign_in(db, "one@example.com", "another password")
    assert db.scalars(select(UserSession)).all() == []


def test_get_session_user_returns_user_for_valid_token(db):
    user = accounts.create_user(db, "one@example.com", PASSWORD)
    _, token = accounts.sign_in(db, "one@example.com", PASSWORD)
    assert accounts.get_session_user(db, token).id == user.id
    assert accounts.get_session_user(db, "not-a-real-token") is None
    assert accounts.get_session_user(db, "") is None
    assert accounts.get_session_user(db, None) is None  # type: ignore[arg-type]
    assert accounts.get_session_user(db, "x" * 500) is None


def test_expired_session_returns_none_and_is_deleted(db):
    accounts.create_user(db, "one@example.com", PASSWORD)
    _, token = accounts.sign_in(db, "one@example.com", PASSWORD)
    row = db.scalar(select(UserSession))
    row.expires_at = utcnow() - timedelta(seconds=1)
    db.commit()

    assert accounts.get_session_user(db, token) is None
    assert db.scalars(select(UserSession)).all() == []


def test_expiry_check_handles_naive_sqlite_datetimes(db):
    # SQLite returns datetimes without timezone info. Force both cases.
    accounts.create_user(db, "one@example.com", PASSWORD)
    _, token = accounts.sign_in(db, "one@example.com", PASSWORD)

    row = db.scalar(select(UserSession))
    naive_future = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1)
    row.expires_at = naive_future
    db.commit()
    db.expire_all()
    loaded = db.scalar(select(UserSession))
    assert loaded.expires_at.tzinfo is None
    assert accounts.get_session_user(db, token) is not None

    loaded.expires_at = (
        datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
    )
    db.commit()
    db.expire_all()
    assert accounts.get_session_user(db, token) is None
    assert db.scalars(select(UserSession)).all() == []


def test_as_utc_treats_naive_as_utc_and_converts_aware():
    naive = datetime(2026, 1, 2, 3, 4, 5)
    aware = naive.replace(tzinfo=timezone.utc)
    assert as_utc(naive) == aware
    assert as_utc(naive).tzinfo is timezone.utc
    other = naive.replace(tzinfo=timezone(timedelta(hours=2)))
    assert as_utc(other) == aware - timedelta(hours=2)


def test_sign_out_deletes_only_that_session(db):
    user = accounts.create_user(db, "one@example.com", PASSWORD)
    _, first = accounts.sign_in(db, "one@example.com", PASSWORD)
    _, second = accounts.sign_in(db, "one@example.com", PASSWORD)
    assert first != second

    assert accounts.sign_out(db, first) is True
    assert accounts.get_session_user(db, first) is None
    assert accounts.get_session_user(db, second).id == user.id
    assert accounts.sign_out(db, first) is False
    assert accounts.sign_out(db, "") is False


def test_session_ttl_is_used_and_validated(db):
    accounts.create_user(db, "one@example.com", PASSWORD)
    user, token = accounts.sign_in(db, "one@example.com", PASSWORD, ttl_days=2)
    row = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_session_token(token))
    )
    delta = as_utc(row.expires_at) - as_utc(row.created_at)
    assert delta == timedelta(days=2)
    with pytest.raises(ValueError):
        accounts.create_session(db, user, ttl_days=0)


def test_purge_expired_sessions_removes_only_old_rows(db):
    accounts.create_user(db, "one@example.com", PASSWORD)
    _, old_token = accounts.sign_in(db, "one@example.com", PASSWORD)
    _, good_token = accounts.sign_in(db, "one@example.com", PASSWORD)
    old_row = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == hash_session_token(old_token)
        )
    )
    old_row.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(
        minutes=1
    )
    db.commit()

    assert accounts.purge_expired_sessions(db) == 1
    remaining = db.scalars(select(UserSession)).all()
    assert len(remaining) == 1
    assert remaining[0].token_hash == hash_session_token(good_token)
    assert accounts.purge_expired_sessions(db) == 0
