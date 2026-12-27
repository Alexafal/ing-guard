"""CSRF protection for account forms (double-submit cookie).

The server puts a random token in a cookie and in a hidden form field.
A POST is accepted only when both values exist and match. The session
cookie is also SameSite=Lax, which blocks cross-site POST cookies in
current browsers. Both layers are used.
"""

from __future__ import annotations

import hmac
import secrets

from fastapi import Request

from . import config

CSRF_COOKIE_NAME = "ing_guard_csrf"
CSRF_FIELD_NAME = "csrf_token"
_MAX_TOKEN_LENGTH = 200
_MIN_TOKEN_LENGTH = 20


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def _looks_valid(token) -> bool:
    if not isinstance(token, str):
        return False
    if not (_MIN_TOKEN_LENGTH <= len(token) <= _MAX_TOKEN_LENGTH):
        return False
    return all(ch.isalnum() or ch in "-_" for ch in token)


def verify_csrf(request: Request, submitted: str) -> bool:
    """True when the submitted token matches the CSRF cookie."""
    cookie = request.cookies.get(CSRF_COOKIE_NAME)
    if not _looks_valid(cookie) or not _looks_valid(submitted):
        return False
    return hmac.compare_digest(cookie, submitted)


async def csrf_cookie_middleware(request: Request, call_next):
    """Make sure a CSRF token is available for server-rendered forms.

    The token is stored in request.state.csrf_token for templates. If the
    cookie was missing, a new cookie is set on the response.
    """
    cookie = request.cookies.get(CSRF_COOKIE_NAME)
    new_token = None
    if _looks_valid(cookie):
        request.state.csrf_token = cookie
    else:
        new_token = new_csrf_token()
        request.state.csrf_token = new_token
    response = await call_next(request)
    if new_token is not None:
        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=new_token,
            path="/",
            httponly=True,
            samesite="lax",
            secure=config.SESSION_COOKIE_SECURE,
        )
    return response
