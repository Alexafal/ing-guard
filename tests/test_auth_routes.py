"""Tests for the account web routes: sign up, sign in, sign out, cookies."""

import io
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select

from web import accounts, config
from web.auth_routes import SESSION_COOKIE_NAME
from web.csrf import CSRF_COOKIE_NAME
from web.db import create_engine_for, get_db, make_session_factory
from web.main import app
from web.models import User, UserSession

ROOT = Path(__file__).resolve().parent.parent
PASSWORD = "correct horse battery staple"


@pytest.fixture()
def env(tmp_path):
    url = f"sqlite:///{tmp_path / 'routes.sqlite'}"
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    engine = create_engine_for(url)
    factory = make_session_factory(engine)

    def _override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    try:
        with TestClient(app, base_url="http://testserver") as client:
            yield client, factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _form_token(html: str) -> str:
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "CSRF hidden field missing"
    return match.group(1)


def _sign_up(client, email="new@example.com", password=PASSWORD, token=None):
    if token is None:
        token = _form_token(client.get("/signup").text)
    return client.post(
        "/signup",
        data={"email": email, "password": password, "csrf_token": token},
        follow_redirects=False,
    )


def _sign_in(client, email="one@example.com", password=PASSWORD, token=None):
    if token is None:
        token = _form_token(client.get("/signin").text)
    return client.post(
        "/signin",
        data={"email": email, "password": password, "csrf_token": token},
        follow_redirects=False,
    )


# --- pages ------------------------------------------------------------

def test_signup_page_renders_and_sets_csrf_cookie(env):
    client, _ = env
    response = client.get("/signup")
    assert response.status_code == 200
    token = _form_token(response.text)
    assert client.cookies.get(CSRF_COOKIE_NAME) == token
    assert "Create an account" in response.text
    assert 'action="/signup"' in response.text


def test_signin_page_renders(env):
    client, _ = env
    response = client.get("/signin")
    assert response.status_code == 200
    assert "Sign in" in response.text
    assert 'action="/signin"' in response.text
    assert "Wrong email or password" not in response.text


def test_index_signed_out_shows_auth_links(env):
    client, _ = env
    response = client.get("/")
    assert response.status_code == 200
    assert 'href="/signin"' in response.text
    assert 'href="/signup"' in response.text
    assert "Sign out" not in response.text


# --- sign up ----------------------------------------------------------

def test_signup_creates_account_session_cookie_and_signs_in(env):
    client, factory = env
    response = _sign_up(client, email="  New@Example.COM  ")
    assert response.status_code == 303
    assert response.headers["location"] == "/"

    cookie = response.headers["set-cookie"]
    assert SESSION_COOKIE_NAME + "=" in cookie
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()
    assert "Path=/" in cookie
    assert f"Max-Age={config.SESSION_TTL_DAYS * 86400}" in cookie

    home = client.get("/")
    assert "Signed in as" in home.text
    assert "new@example.com" in home.text
    assert "Sign out" in home.text

    with factory() as db:
        user = db.scalar(select(User).where(User.email == "new@example.com"))
        assert user is not None
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
        # The raw cookie token is not stored in the database.
        session = db.scalar(select(UserSession))
        assert session is not None
        assert client.cookies.get(SESSION_COOKIE_NAME) not in session.token_hash


def test_signup_duplicate_email_shows_error(env):
    client, factory = env
    with factory() as db:
        accounts.create_user(db, "taken@example.com", PASSWORD)

    response = _sign_up(client, email="TAKEN@example.com")
    assert response.status_code == 400
    assert "already exists" in response.text
    assert SESSION_COOKIE_NAME not in response.headers.get("set-cookie", "")
    with factory() as db:
        assert len(db.scalars(select(User)).all()) == 1


@pytest.mark.parametrize(
    "email,password,message",
    [
        ("not-an-email", PASSWORD, "valid email address"),
        ("ok@example.com", "abc123", "10 to 128 characters"),
        ("ok@example.com", "z" * 129, "10 to 128 characters"),
    ],
)
def test_signup_invalid_input_shows_error_and_never_echoes_password(
    env, email, password, message,
):
    client, factory = env
    response = _sign_up(client, email=email, password=password)
    assert response.status_code == 400
    assert message in response.text
    assert password not in response.text
    assert SESSION_COOKIE_NAME not in response.headers.get("set-cookie", "")
    with factory() as db:
        assert db.scalars(select(User)).all() == []


# --- sign in / sign out -----------------------------------------------

def test_signin_wrong_password_and_unknown_email_show_same_error(env):
    client, factory = env
    with factory() as db:
        accounts.create_user(db, "one@example.com", PASSWORD)

    wrong = _sign_in(client, email="one@example.com", password="not the password")
    unknown = _sign_in(client, email="nobody@example.com", password=PASSWORD)
    assert wrong.status_code == 400
    assert unknown.status_code == 400
    assert accounts.MESSAGE_INVALID_CREDENTIALS in wrong.text
    assert accounts.MESSAGE_INVALID_CREDENTIALS in unknown.text
    assert SESSION_COOKIE_NAME not in wrong.headers.get("set-cookie", "")
    assert SESSION_COOKIE_NAME not in unknown.headers.get("set-cookie", "")
    assert "Signed in as" not in wrong.text


def test_signin_success_then_logout_deletes_session_and_clears_cookie(env):
    client, factory = env
    with factory() as db:
        accounts.create_user(db, "one@example.com", PASSWORD)

    response = _sign_in(client, email=" ONE@Example.com ")
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert SESSION_COOKIE_NAME in response.headers["set-cookie"]

    home = client.get("/")
    assert "Signed in as" in home.text
    assert "one@example.com" in home.text

    logout_token = _form_token(home.text)
    out = client.post(
        "/logout", data={"csrf_token": logout_token}, follow_redirects=False,
    )
    assert out.status_code == 303
    cleared = out.headers.get("set-cookie", "")
    assert SESSION_COOKIE_NAME in cleared
    assert "Max-Age=0" in cleared

    after = client.get("/")
    assert "Signed in as" not in after.text
    assert 'href="/signin"' in after.text
    with factory() as db:
        assert db.scalars(select(UserSession)).all() == []


def test_signed_in_user_is_redirected_from_auth_pages(env):
    client, _ = env
    assert _sign_up(client).status_code == 303
    for path in ("/signin", "/signup"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303
        assert response.headers["location"] == "/"


def test_logout_without_session_still_redirects(env):
    client, _ = env
    token = _form_token(client.get("/signin").text)
    response = client.post(
        "/logout", data={"csrf_token": token}, follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/"


# --- CSRF -------------------------------------------------------------

def test_signup_without_csrf_cookie_is_rejected(env):
    client, factory = env
    response = client.post(
        "/signup",
        data={"email": "x@example.com", "password": PASSWORD},
        follow_redirects=False,
    )
    assert response.status_code == 403
    assert SESSION_COOKIE_NAME not in response.headers.get("set-cookie", "")
    with factory() as db:
        assert db.scalars(select(User)).all() == []


def test_signin_with_mismatched_csrf_token_is_rejected(env):
    client, factory = env
    with factory() as db:
        accounts.create_user(db, "one@example.com", PASSWORD)
    client.get("/signin")
    response = client.post(
        "/signin",
        data={
            "email": "one@example.com",
            "password": PASSWORD,
            "csrf_token": "not-the-real-token-value-1234567890",
        },
        follow_redirects=False,
    )
    assert response.status_code == 403
    assert SESSION_COOKIE_NAME not in response.headers.get("set-cookie", "")
    with factory() as db:
        assert db.scalars(select(UserSession)).all() == []


def test_logout_without_csrf_token_is_rejected_and_keeps_session(env):
    client, factory = env
    with factory() as db:
        accounts.create_user(db, "one@example.com", PASSWORD)
    assert _sign_in(client).status_code == 303

    response = client.post("/logout", follow_redirects=False)
    assert response.status_code == 403
    with factory() as db:
        assert len(db.scalars(select(UserSession)).all()) == 1
    assert "Signed in as" in client.get("/").text


# --- cookie flags / session state -------------------------------------

def test_session_cookie_is_secure_when_configured(env, monkeypatch):
    monkeypatch.setattr(config, "SESSION_COOKIE_SECURE", True)
    # Secure cookies only come back over https, so use an https test server.
    with TestClient(app, base_url="https://testserver") as client:
        token = _form_token(client.get("/signup").text)
        response = _sign_up(client, token=token)
        assert response.status_code == 303
        cookie = response.headers["set-cookie"]
        assert SESSION_COOKIE_NAME + "=" in cookie
        assert "Secure" in cookie
        assert "Signed in as" in client.get("/").text


def test_expired_session_cookie_shows_signed_out(env):
    client, factory = env
    with factory() as db:
        user = accounts.create_user(db, "one@example.com", PASSWORD)
        token = accounts.create_session(db, user)
        row = db.scalar(select(UserSession))
        row.expires_at = (
            datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        )
        db.commit()

    client.cookies.set(SESSION_COOKIE_NAME, token)
    home = client.get("/")
    assert "Signed in as" not in home.text
    assert 'href="/signin"' in home.text
    with factory() as db:
        assert db.scalars(select(UserSession)).all() == []


def test_bogus_session_cookie_shows_signed_out(env):
    client, _ = env
    client.cookies.set(SESSION_COOKIE_NAME, "bogus-token-value")
    home = client.get("/")
    assert home.status_code == 200
    assert "Signed in as" not in home.text
    assert 'href="/signin"' in home.text


def test_scanner_still_works_signed_out(env):
    client, _ = env
    response = client.post(
        "/", data={"menu_text": "Garlic Bread - butter, herbs"},
    )
    assert response.status_code == 200
    assert "Contains Onion &amp; garlic" in response.text


# --- account export ---------------------------------------------------

def test_export_requires_sign_in(env):
    client, _ = env
    response = client.get("/account/export", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/signin"


def test_export_returns_only_email_and_creation_time(env):
    client, factory = env
    with factory() as db:
        user = accounts.create_user(db, "one@example.com", PASSWORD)
        token = accounts.create_session(db, user)
        session = db.scalar(select(UserSession))
        token_hash = session.token_hash
        password_hash = user.password_hash

    client.cookies.set(SESSION_COOKIE_NAME, token)
    response = client.get("/account/export")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"

    data = response.json()
    assert data["account"]["email"] == "one@example.com"
    assert "created_at" in data["account"]
    assert "exported_at" in data

    body = response.text
    assert PASSWORD not in body
    assert "$argon2" not in body
    assert password_hash not in body
    assert token_hash not in body
    assert token not in body


def test_signed_in_bar_links_to_export_and_delete(env):
    client, _ = env
    assert _sign_up(client).status_code == 303
    home = client.get("/")
    assert 'href="/account/export"' in home.text
    assert 'href="/account/delete"' in home.text


# --- account deletion ------------------------------------------------

def test_delete_page_requires_sign_in(env):
    client, _ = env
    response = client.get("/account/delete", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/signin"


def test_delete_page_renders_password_form_for_signed_in_user(env):
    client, _ = env
    assert _sign_up(client).status_code == 303
    response = client.get("/account/delete")
    assert response.status_code == 200
    assert 'action="/account/delete"' in response.text
    assert 'name="password"' in response.text
    assert "cannot be undone" in response.text
    assert 'href="/account/export"' in response.text


def test_delete_post_signed_out_redirects_to_sign_in(env):
    client, factory = env
    token = _form_token(client.get("/signin").text)
    response = client.post(
        "/account/delete",
        data={"password": PASSWORD, "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/signin"
    with factory() as db:
        assert db.scalars(select(User)).all() == []


def test_delete_without_csrf_is_rejected_and_keeps_account(env):
    client, factory = env
    assert _sign_up(client).status_code == 303
    response = client.post(
        "/account/delete", data={"password": PASSWORD},
        follow_redirects=False,
    )
    assert response.status_code == 403
    with factory() as db:
        assert len(db.scalars(select(User)).all()) == 1
        assert len(db.scalars(select(UserSession)).all()) == 1


def test_delete_with_wrong_password_is_rejected_and_keeps_account(env):
    client, factory = env
    assert _sign_up(client).status_code == 303
    token = _form_token(client.get("/account/delete").text)
    response = client.post(
        "/account/delete",
        data={"password": "not the password", "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert accounts.MESSAGE_WRONG_PASSWORD in response.text
    assert PASSWORD not in response.text
    assert "Signed in as" in response.text
    with factory() as db:
        assert len(db.scalars(select(User)).all()) == 1
        assert len(db.scalars(select(UserSession)).all()) == 1


def test_delete_account_removes_user_sessions_and_clears_cookie(env):
    client, factory = env
    assert _sign_up(client, email="gone@example.com").status_code == 303
    with factory() as db:
        user = db.scalar(select(User).where(User.email == "gone@example.com"))
        user_id = user.id
        # A second session for the same user, and another account.
        accounts.create_session(db, user)
        other = accounts.create_user(db, "other@example.com", PASSWORD)
        accounts.create_session(db, other)

    token = _form_token(client.get("/account/delete").text)
    response = client.post(
        "/account/delete",
        data={"password": PASSWORD, "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 200
    assert "Your account was deleted" in response.text
    assert "gone@example.com" not in response.text
    assert "Signed in as" not in response.text
    cleared = response.headers.get("set-cookie", "")
    assert SESSION_COOKIE_NAME in cleared
    assert "Max-Age=0" in cleared

    with factory() as db:
        assert [u.email for u in db.scalars(select(User)).all()] == [
            "other@example.com"
        ]
        sessions = db.scalars(select(UserSession)).all()
        assert len(sessions) == 1
        assert sessions[0].user_id != user_id

    home = client.get("/")
    assert 'href="/signin"' in home.text
    assert "Signed in as" not in home.text


def test_delete_post_with_stale_session_redirects_to_sign_in(env):
    client, factory = env
    assert _sign_up(client).status_code == 303
    token = _form_token(client.get("/account/delete").text)
    with factory() as db:
        # Remove the user and sessions, as if the account was deleted elsewhere.
        db.delete(db.scalar(select(User)))
        db.commit()
    response = client.post(
        "/account/delete",
        data={"password": PASSWORD, "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/signin"


# --- account logic: export and delete ---------------------------------

def test_export_account_data_for_missing_user_is_none(env):
    _, factory = env
    with factory() as db:
        assert accounts.export_account_data(db, "missing-id") is None
        assert accounts.export_account_data(db, "") is None


def test_delete_account_wrong_password_then_success(env):
    _, factory = env
    with factory() as db:
        user = accounts.create_user(db, "one@example.com", PASSWORD)
        accounts.create_session(db, user)
        user_id = user.id
        with pytest.raises(accounts.InvalidCredentialsError):
            accounts.delete_account(db, user_id, "not the password")
        assert db.get(User, user_id) is not None

        accounts.delete_account(db, user_id, PASSWORD)
        assert db.get(User, user_id) is None
        assert db.scalars(select(UserSession)).all() == []

        with pytest.raises(accounts.InvalidCredentialsError):
            accounts.delete_account(db, user_id, PASSWORD)


# --- per-account profile storage --------------------------------------

def test_index_profile_storage_key_is_scoped_per_account(env):
    client, factory = env

    signed_out = client.get("/")
    assert signed_out.status_code == 200
    assert 'var STORAGE_KEY = "ing_guard_profiles_v1";' in signed_out.text

    assert _sign_up(client, email="a@example.com").status_code == 303
    with factory() as db:
        a_id = db.scalar(select(User).where(User.email == "a@example.com")).id
    home_a = client.get("/")
    key_a = f'var STORAGE_KEY = "ing_guard_profiles_v1:u:{a_id}";'
    assert key_a in home_a.text
    assert 'ing_guard_profiles_v1";' not in home_a.text

    logout_token = _form_token(home_a.text)
    assert client.post(
        "/logout", data={"csrf_token": logout_token}, follow_redirects=False,
    ).status_code == 303

    assert _sign_up(client, email="b@example.com").status_code == 303
    with factory() as db:
        b_id = db.scalar(select(User).where(User.email == "b@example.com")).id
    home_b = client.get("/")
    assert a_id != b_id
    assert f'var STORAGE_KEY = "ing_guard_profiles_v1:u:{b_id}";' in home_b.text
    assert key_a not in home_b.text


def test_scan_post_keeps_account_profile_storage_key(env):
    client, factory = env
    assert _sign_up(client, email="scan@example.com").status_code == 303
    with factory() as db:
        uid = db.scalar(select(User).where(User.email == "scan@example.com")).id
    key = f'var STORAGE_KEY = "ing_guard_profiles_v1:u:{uid}";'

    response = client.post(
        "/", data={"menu_text": "Garlic Bread - butter, herbs"},
    )
    assert response.status_code == 200
    assert key in response.text

    empty = client.post("/", data={"menu_text": "   "})
    assert empty.status_code == 200
    assert key in empty.text


def test_review_page_category_storage_key_is_scoped_per_account(env, monkeypatch):
    import allium_scanner.ocr as ocr_module

    client, factory = env
    assert _sign_up(client, email="photo@example.com").status_code == 303
    with factory() as db:
        uid = db.scalar(select(User).where(User.email == "photo@example.com")).id

    monkeypatch.setattr(
        ocr_module, "extract_text",
        lambda *args, **kwargs: SimpleNamespace(
            text="Garlic Bread", warnings=[], mean_confidence=95.0,
        ),
    )
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(buffer, format="PNG")
    response = client.post(
        "/upload",
        files={"file": ("menu.png", buffer.getvalue(), "image/png")},
    )
    assert response.status_code == 200
    assert f'var KEY = "ing_guard_categories:u:{uid}";' in response.text


def test_delete_success_page_removes_only_this_accounts_local_data(env):
    client, factory = env
    assert _sign_up(client, email="gone@example.com").status_code == 303
    with factory() as db:
        uid = db.scalar(select(User).where(User.email == "gone@example.com")).id
        other = accounts.create_user(db, "other@example.com", PASSWORD)
        other_id = other.id

    token = _form_token(client.get("/account/delete").text)
    response = client.post(
        "/account/delete",
        data={"password": PASSWORD, "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 200
    assert "localStorage.removeItem" in response.text
    assert f'"ing_guard_profiles_v1:u:{uid}"' in response.text
    assert f'"ing_guard_categories:u:{uid}"' in response.text
    assert other_id not in response.text
