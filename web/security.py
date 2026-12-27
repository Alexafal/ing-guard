"""Password hashing and session token helpers.

Passwords are hashed with Argon2id. Session tokens are random opaque
strings; only their SHA-256 hash is stored in the database.
"""

from __future__ import annotations

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import (
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)

# Argon2id with the OWASP-recommended minimum: 19 MiB would be enough,
# 64 MiB is stronger and still fast on a laptop.
password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)

PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 128

# 32 random bytes = 256 bits, URL-safe text (43 characters).
SESSION_TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    """Hash a plain password. Returns an Argon2id hash string."""
    if not isinstance(password, str):
        raise TypeError("password must be a string")
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Check a password against a stored hash. Never raises on bad input."""
    if not isinstance(password_hash, str) or not isinstance(password, str):
        return False
    # Bound the work: do not hash very large inputs.
    if len(password) > PASSWORD_MAX_LENGTH:
        return False
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, ValueError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """True when the hash uses weaker settings than the current defaults."""
    try:
        return password_hasher.check_needs_rehash(password_hash)
    except (VerificationError, InvalidHashError, ValueError):
        return False


def new_session_token() -> str:
    """Return a new random session token (the value given to the client)."""
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_session_token(token: str) -> str:
    """Return the SHA-256 hex digest stored in the database."""
    if not isinstance(token, str):
        raise TypeError("token must be a string")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
