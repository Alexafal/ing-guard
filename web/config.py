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
MAX_UPLOAD_MB = _int("MAX_UPLOAD_MB", 8)

# OCR settings (Slice 4). Tesseract is a system binary; TESSERACT_CMD
# overrides its path (needed on Windows, where it is not on PATH).
OCR_LANGS = os.environ.get("OCR_LANGS", "eng+ind")
OCR_ENGINE = os.environ.get("OCR_ENGINE", "tesseract")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or None
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
TESSERACT_CMD = os.environ.get("TESSERACT_CMD") or None
OCR_TIMEOUT_SECONDS = _int("OCR_TIMEOUT_SECONDS", 30)
# Reject images whose pixel count exceeds this to avoid decompression bombs.
MAX_IMAGE_PIXELS = _int("MAX_IMAGE_PIXELS", 25_000_000)
