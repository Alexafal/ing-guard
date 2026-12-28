"""Account pages and routes: sign up, sign in, sign out, export, delete.

The session cookie is HttpOnly and SameSite=Lax. It is Secure when
SESSION_COOKIE_SECURE is enabled (use that in production with HTTPS).
Account forms require a CSRF token (see csrf.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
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
PROFILE_STORAGE_KEY = "ing_guard_profiles_v1"
CATEGORY_STORAGE_KEY = "ing_guard_categories"


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str


def profile_storage_key(current_user: Optional[CurrentUser]) -> str:
    """Return the browser storage key for profiles, scoped per account."""
    if current_user is None:
        return PROFILE_STORAGE_KEY
    return f"{PROFILE_STORAGE_KEY}:u:{current_user.id}"


def category_storage_key(current_user: Optional[CurrentUser]) -> str:
    """Return the review-page category storage key, scoped per account."""
    if current_user is None:
        return CATEGORY_STORAGE_KEY
    return f"{CATEGORY_STORAGE_KEY}:u:{current_user.id}"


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


def _redirect_signin() -> RedirectResponse:
    return RedirectResponse("/signin", status_code=303)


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

    @router.get("/account/export")
    def export_account(
        current_user: Optional[CurrentUser] = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        if current_user is None:
            return _redirect_signin()
        data = accounts.export_account_data(db, current_user.id)
        if data is None:
            return _redirect_signin()
        return JSONResponse(
            content=data,
            headers={
                "Content-Disposition": 'attachment; filename="ing-guard-account.json"',
                "Cache-Control": "no-store",
            },
        )

    @router.get("/account/delete", response_class=HTMLResponse)
    def delete_account_form(
        request: Request,
        current_user: Optional[CurrentUser] = Depends(get_current_user),
    ):
        if current_user is None:
            return _redirect_signin()
        return templates.TemplateResponse(
            request, "account_delete.html",
            {"error": None, "current_user": current_user},
        )

    @router.post("/account/delete", response_class=HTMLResponse)
    def delete_account_submit(
        request: Request,
        password: str = Form(default=""),
        csrf_token: str = Form(default=""),
        current_user: Optional[CurrentUser] = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        if current_user is None:
            return _redirect_signin()
        if not verify_csrf(request, csrf_token):
            return templates.TemplateResponse(
                request, "account_delete.html",
                {"error": MESSAGE_CSRF_FAILED, "current_user": current_user},
                status_code=403,
            )
        try:
            accounts.delete_account(db, current_user.id, password)
        except InvalidCredentialsError:
            return templates.TemplateResponse(
                request, "account_delete.html",
                {
                    "error": accounts.MESSAGE_WRONG_PASSWORD,
                    "current_user": current_user,
                },
                status_code=400,
            )
        response = templates.TemplateResponse(
            request, "account_deleted.html",
            {
                "current_user": None,
                "profile_storage_key": profile_storage_key(current_user),
                "category_storage_key": category_storage_key(current_user),
            },
        )
        clear_session_cookie(response)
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
