"""Settings read from environment variables."""

import os
from pathlib import Path

# Load a local .env file if present (simple, no extra dependency).
_env_path = Path(__file__).resolve().parent.parent / ".env"
if _env_path.exists():
    for _line in _env_path.read_text().splitlines():
        _line = _line.strip()
        if not _line or _line.startswith("#") or "=" not in _line:
            continue
        _key, _value = _line.split("=", 1)
        _key = _key.strip()
        _value = _value.strip().strip('"').strip("'")
        if _key and _key not in os.environ:
            os.environ[_key] = _value


def _float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None:
        # Fall back to web.config attribute if present.
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


# Defaults are safe for local use. Override in .env for production.
MAX_ITEMS = _int("MAX_ITEMS", 200)
MAX_TEXT_CHARS = _int("MAX_TEXT_CHARS", 20000)
MAX_UPLOAD_MB = _int("MAX_UPLOAD_MB", 8)

# OCR settings (Slice 4). Tesseract is a system binary; TESSERACT_CMD
# overrides its path (needed on Windows, where it is not on PATH).
OCR_LANGS = os.environ.get("OCR_LANGS", "eng+ind")
OCR_ENGINE = os.environ.get("OCR_ENGINE", "tesseract")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or None
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
TESSERACT_CMD = os.environ.get("TESSERACT_CMD") or None
OCR_TIMEOUT_SECONDS = _int("OCR_TIMEOUT_SECONDS", 30)
# Large photos are downscaled to fit these limits before OCR.
MAX_IMAGE_PIXELS = _int("MAX_IMAGE_PIXELS", 25_000_000)
MAX_IMAGE_SIDE = _int("MAX_IMAGE_SIDE", 2400)
GEMINI_MAX_IMAGE_SIDE = _int("GEMINI_MAX_IMAGE_SIDE", 2048)

OCR_PSM = _int("OCR_PSM", 4)
COLUMN_GAP_RATIO = _float("COLUMN_GAP_RATIO", 0.02)

# Accounts database (Slice 9). Default is a local SQLite file in data/.
# The file is gitignored (*.sqlite).
_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "app.sqlite"
DATABASE_URL = os.environ.get("DATABASE_URL") or "sqlite:///" + str(_DEFAULT_DB_PATH)

# Session lifetime in days (Slice 9).
SESSION_TTL_DAYS = _int("SESSION_TTL_DAYS", 30)

# Mark cookies Secure (HTTPS only) in production. Off by default for local use.
SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)
