"""Settings read from environment variables."""

import os


def _int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


# Defaults are safe for local use. Override in .env for production.
MAX_ITEMS = _int("MAX_ITEMS", 200)
MAX_TEXT_CHARS = _int("MAX_TEXT_CHARS", 20000)
