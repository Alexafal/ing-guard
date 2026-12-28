"""Allium menu scanner package."""

from .checker import CategoryResult, Match, ScanResult, Tier, Verdict, scan
from .menu import (
    ItemResult,
    MenuItem,
    load_menu_csv,
    parse_menu_text,
    scan_menu,
)

__all__ = [
    "CategoryResult",
    "ItemResult",
    "Match",
    "MenuItem",
    "ScanResult",
    "Tier",
    "Verdict",
    "load_menu_csv",
    "parse_menu_text",
    "scan",
    "scan_menu",
]

# OCR is optional: it needs pytesseract + Pillow (and the Tesseract binary).
try:
    from .ocr import (
        OcrBusyError,
        OcrError,
        OcrResult,
        OcrUnavailableError,
        extract_text,
        installed_tesseract_languages,
    )

    __all__ += [
        "OcrBusyError",
        "OcrError",
        "OcrResult",
        "OcrUnavailableError",
        "extract_text",
    ]
except Exception:  # pragma: no cover - optional dependency missing
    pass
