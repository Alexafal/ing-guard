"""Account pages and routes: sign up, sign in, sign out.

The session cookie is HttpOnly and SameSite=Lax. It is Secure when
SESSION_COOKIE_SECURE is enabled (use that in production with HTTPS).
Account forms require a CSRF token (see csrf.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from . import accounts, config
from .accounts import (
    MESSAGE_INVALID_CREDENTIALS,
    AccountError,
    InvalidCredentialsError,
)
from .config import SESSION_TTL_DAYS
from .csrf import verify_csrf
from .db import get_db

SESSION_COOKIE_NAME = "ing_guard_session"
MESSAGE_CSRF_FAILED = "This form has expired. Reload the page and try again."


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str


def set_session_cookie(response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_DAYS * 86400,
        path="/",
        httponly=True,
        samesite="lax",
        secure=config.SESSION_COOKIE_SECURE,
    )


def clear_session_cookie(response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=config.SESSION_COOKIE_SECURE,
    )


def get_current_user(
    request: Request, db: Session = Depends(get_db),
) -> Optional[CurrentUser]:
    """Return the signed-in user from the session cookie, or None."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    user = accounts.get_session_user(db, token)
    if user is None:
        return None
    return CurrentUser(id=user.id, email=user.email)


def _redirect_home() -> RedirectResponse:
    return RedirectResponse("/", status_code=303)


def build_auth_router(templates) -> APIRouter:
    router = APIRouter()

    @router.get("/signup", response_class=HTMLResponse)
    def signup_form(
        request: Request,
        current_user: Optional[CurrentUser] = Depends(get_current_user),
    ):
        if current_user is not None:
            return _redirect_home()
        return templates.TemplateResponse(
            request, "signup.html",
            {"email": "", "error": None, "current_user": current_user},
        )

    @router.post("/signup", response_class=HTMLResponse)
    def signup_submit(
        request: Request,
        email: str = Form(default=""),
        password: str = Form(default=""),
        csrf_token: str = Form(default=""),
        db: Session = Depends(get_db),
    ):
        if not verify_csrf(request, csrf_token):
            return templates.TemplateResponse(
                request, "signup.html",
                {"email": "", "error": MESSAGE_CSRF_FAILED, "current_user": None},
                status_code=403,
            )
        try:
            user = accounts.create_user(db, email, password)
        except AccountError as error:
            return templates.TemplateResponse(
                request, "signup.html",
                {
                    "email": email.strip()[:accounts.EMAIL_MAX_LENGTH],
                    "error": str(error),
                    "current_user": None,
                },
                status_code=400,
            )
        token = accounts.create_session(db, user)
        response = _redirect_home()
        set_session_cookie(response, token)
        return response

    @router.get("/signin", response_class=HTMLResponse)
    def signin_form(
        request: Request,
        current_user: Optional[CurrentUser] = Depends(get_current_user),
    ):
        if current_user is not None:
            return _redirect_home()
        return templates.TemplateResponse(
            request, "signin.html",
            {"email": "", "error": None, "current_user": current_user},
        )

    @router.post("/signin", response_class=HTMLResponse)
    def signin_submit(
        request: Request,
        email: str = Form(default=""),
        password: str = Form(default=""),
        csrf_token: str = Form(default=""),
        db: Session = Depends(get_db),
    ):
        if not verify_csrf(request, csrf_token):
            return templates.TemplateResponse(
                request, "signin.html",
                {"email": "", "error": MESSAGE_CSRF_FAILED, "current_user": None},
                status_code=403,
            )
        try:
            user, token = accounts.sign_in(db, email, password)
        except InvalidCredentialsError:
            return templates.TemplateResponse(
                request, "signin.html",
                {
                    "email": email.strip()[:accounts.EMAIL_MAX_LENGTH],
                    "error": MESSAGE_INVALID_CREDENTIALS,
                    "current_user": None,
                },
                status_code=400,
            )
        except AccountError as error:
            return templates.TemplateResponse(
                request, "signin.html",
                {
                    "email": email.strip()[:accounts.EMAIL_MAX_LENGTH],
                    "error": str(error),
                    "current_user": None,
                },
                status_code=400,
            )
        response = _redirect_home()
        set_session_cookie(response, token)
        return response

    @router.post("/logout")
    def logout_submit(
        request: Request,
        csrf_token: str = Form(default=""),
        db: Session = Depends(get_db),
    ):
        if not verify_csrf(request, csrf_token):
            return HTMLResponse(
                "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">"
                "<title>Sign out</title>"
                f"<p>{MESSAGE_CSRF_FAILED}</p>"
                "<p><a href=\"/\">Go back</a></p></html>",
                status_code=403,
            )
        token = request.cookies.get(SESSION_COOKIE_NAME)
        if token:
            accounts.sign_out(db, token)
        response = _redirect_home()
        clear_session_cookie(response)
        return response

    return router
