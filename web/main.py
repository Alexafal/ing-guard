"""FastAPI app for the allium scanner."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import io

from PIL import Image

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape
from pydantic import BaseModel, Field

from allium_scanner import MenuItem, parse_menu_text, scan_menu
from allium_scanner.checker import (
    MAX_INPUT_CHARS, _normalize_custom_terms, scan as scan_text,
)
from allium_scanner.ocr import OcrBusyError, OcrError, OcrUnavailableError
from allium_scanner.languages import LANGUAGES, TESSERACT_CODES
from allium_scanner.triggers import REGISTRY
import allium_scanner.ocr as ocr_module
from .auth_routes import (
    CurrentUser,
    build_auth_router,
    category_storage_key,
    get_current_user,
    profile_storage_key,
)
from .config import MAX_ITEMS, MAX_TEXT_CHARS, MAX_UPLOAD_MB
from .csrf import csrf_cookie_middleware

app = FastAPI(title="Allium scanner")
app.middleware("http")(csrf_cookie_middleware)

_BASE_DIR = Path(__file__).resolve().parent


class _Templates(Jinja2Templates):
    """Add the CSRF token from middleware to every template context."""

    def TemplateResponse(self, request, name, context=None, *args, **kwargs):
        ctx = dict(context or {})
        ctx.setdefault("csrf_token", getattr(request.state, "csrf_token", ""))
        ctx.setdefault("current_user", None)
        return super().TemplateResponse(request, name, ctx, *args, **kwargs)


templates = _Templates(directory=str(_BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(_BASE_DIR / "static")), name="static")
app.include_router(build_auth_router(templates))

VERDICT_KEY = {"RISKY": "risky", "CHECK": "check", "LIKELY_SAFE": "safe"}
TIER_LABEL = {"DIRECT": "Direct", "HIDDEN": "Often hidden", "CONTEXT": "Depends on recipe"}

def _category_label(key: str) -> str:
    category = REGISTRY.get(key)
    return category.label if category else key


def _category_names(keys) -> list[str]:
    return [_category_label(key) for key in keys]


def _selected_categories(raw) -> list[str]:
    """Validate the selected categories. Default to allium when none given."""
    selected = []
    for key in raw or []:
        key = (key or "").strip()
        if key and key not in selected:
            selected.append(key)
    if not selected:
        selected = ["allium"]
    unknown = [key for key in selected if key not in REGISTRY]
    if unknown:
        valid = ", ".join(sorted(REGISTRY))
        raise ValueError(
            "Unknown categories: " + ", ".join(unknown) +
            ". Valid categories: " + valid + "."
        )
    return selected


def _selected_languages(raw) -> list[str]:
    """Validate the selected menu-language hints."""
    selected = []
    for code in raw or []:
        code = (code or "").strip()
        if code and code in LANGUAGES and code not in selected:
            selected.append(code)
    return selected


def _coverage_summary(languages) -> str:
    """Compact 'Checked in' line with reviewed and draft languages grouped."""
    reviewed = []
    draft = []
    for code in languages:
        language = LANGUAGES.get(code)
        if language is None:
            continue
        target = reviewed if language.status == "reviewed" else draft
        target.append(language.name)
    parts = []
    if reviewed:
        parts.append(", ".join(reviewed) + " (reviewed)")
    if draft:
        parts.append(", ".join(draft) + " (draft)")
    return "Checked in: " + "; ".join(parts) + "."


def _verdict_label(verdict: str, category_results: dict, selected: list[str]) -> str:
    if verdict == "RISKY":
        labels = [
            _category_label(key)
            for key in selected
            if category_results.get(key) is not None
            and category_results[key].verdict.value == "RISKY"
        ]
        if not labels:
            labels = [_category_label(key) for key in selected]
        return "Contains " + ", ".join(labels)
    if verdict == "CHECK":
        return "Check with kitchen"
    return "No known triggers found"


def highlight_text(text: str, matches) -> Markup:
    """Wrap matched spans in <mark>, escaping all other text.

    matches may overlap; overlapping ranges are skipped so the markup
    never breaks. Returns a Markup object so Jinja2 does not re-escape it.
    """
    spans = sorted(
        (m.start, m.end) for m in matches if m.end > m.start
    )
    # Drop overlapping spans, keeping the first (longest-ish) at each start.
    selected = []
    covered_end = 0
    for start, end in spans:
        if start < covered_end:
            continue
        selected.append((start, end))
        covered_end = end

    pieces = []
    cursor = 0
    for start, end in selected:
        if start > cursor:
            pieces.append(escape(text[cursor:start]))
        pieces.append(Markup("<mark>") + escape(text[start:end]) + Markup("</mark>"))
        cursor = end
    if cursor < len(text):
        pieces.append(escape(text[cursor:]))
    return Markup("").join(pieces)


templates.env.filters["highlight"] = highlight_text


CATEGORY_GROUPS = [
    {
        "label": "Onion & garlic",
        "items": [
            {"key": "allium", "label": _category_label("allium")},
        ],
    },
    {
        "label": "Common allergens",
        "items": [
            {"key": key, "label": _category_label(key)}
            for key in REGISTRY
            if key != "allium"
        ],
    },
]


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    current_user: Optional[CurrentUser] = Depends(get_current_user),
):
    selected = ["allium"]
    return templates.TemplateResponse(
        request, "index.html",
        {
            "menu_text": "", "empty": False, "error": None, "results": None,
            "summary": None, "ocr": False, "max_upload_mb": MAX_UPLOAD_MB,
            "selected_categories": selected,
            "selected_category_names": _category_names(selected),
            "selected_languages": [],
            "category_groups": CATEGORY_GROUPS,
            "available_languages": sorted(LANGUAGES.items()),
            "profile_storage_key": profile_storage_key(current_user),
            "category_storage_key": category_storage_key(current_user),
            "current_user": current_user,
        },
    )


@app.post("/", response_class=HTMLResponse)
def scan_form(
    request: Request,
    menu_text: str = Form(default=""),
    ocr: str = Form(default=""),
    categories: list[str] = Form(default=[]),
    menu_languages: list[str] = Form(default=[]),
    custom_terms: str = Form(default=""),
    current_user: Optional[CurrentUser] = Depends(get_current_user),
):
    menu_text = menu_text or ""
    empty = not menu_text.strip()
    from_ocr = ocr.strip().lower() in ("1", "true", "yes", "on")
    error = None
    results = None
    summary = None
    safety_matches = []
    safety_coverage_warning = ""
    counts = {"risky": 0, "check": 0, "safe": 0}
    checking_for = None

    try:
        selected = _selected_categories(categories)
    except ValueError as exc:
        selected = ["allium"]
        error = str(exc)
    selected_languages = _selected_languages(menu_languages)
    custom_list = [
        line.strip() for line in custom_terms.splitlines() if line.strip()
    ]

    # Accept one term per line or comma-separated.
    expanded = []
    for item in custom_list:
        expanded.extend(part.strip() for part in item.split(",") if part.strip())
    try:
        selected_custom = _normalize_custom_terms(expanded)
    except ValueError as exc:
        selected_custom = ()
        error = str(exc)

    if empty:
        return templates.TemplateResponse(
            request, "index.html",
            {
                "menu_text": menu_text, "empty": True, "error": None,
                "results": None, "summary": None, "ocr": False,
                "safety_matches": [], "max_upload_mb": MAX_UPLOAD_MB,
                "selected_categories": selected,
                "selected_category_names": _category_names(selected),
                "selected_languages": selected_languages,
                "category_groups": CATEGORY_GROUPS,
                "available_languages": sorted(LANGUAGES.items()),
                "profile_storage_key": profile_storage_key(current_user),
                "category_storage_key": category_storage_key(current_user),
                "current_user": current_user,
            },
        )

    items = [] if error else parse_menu_text(menu_text)

    if not items:
        error = "Nothing to scan: paste at least one dish."
    elif len(items) > MAX_ITEMS:
        error = f"Too many dishes ({len(items)}). The limit is {MAX_ITEMS}."
    else:
        total_chars = sum(len(i.name) + len(i.description) for i in items)
        if total_chars > MAX_TEXT_CHARS:
            error = "Input is too long."
        else:
            try:
                scanned = scan_menu(
                    items,
                    source="ocr" if from_ocr else "text",
                    categories=selected,
                    hint_languages=selected_languages,
                    custom_terms=selected_custom,
                )
            except ValueError as exc:
                error = str(exc)
            else:
                results = []
                counts = {"risky": 0, "check": 0, "safe": 0}
                for r in scanned:
                    verdict = r.scan_result.verdict.value
                    key = VERDICT_KEY[verdict]
                    counts[key] += 1
                    matches = []
                    for m in r.scan_result.matches:
                        matches.append(
                            {
                                "term": m.term,
                                "tier": TIER_LABEL.get(m.tier.value, m.tier.value),
                                "reason": m.reason,
                                "negated": m.negated,
                                "category": m.category,
                                "category_label": _category_label(m.category),
                            }
                        )
                    coverage_line = "Checked in: " + ", ".join(
                        f"{LANGUAGES[code].name} ({LANGUAGES[code].status})"
                        for code in r.scan_result.languages
                    ) + "."
                    results.append(
                        {
                            "name": r.item.name,
                            "verdict": key,
                            "verdict_label": _verdict_label(
                                verdict, r.scan_result.category_results, selected
                            ),
                            "marker": key,
                            "text_html": highlight_text(r.scan_result.text, r.scan_result.matches),
                            "matches": matches,
                            "languages": r.scan_result.languages,
                            "coverage": r.scan_result.coverage,
                            "coverage_warning": r.scan_result.coverage_warning,
                            "coverage_line": coverage_line,
                        }
                    )
                n = len(results)
                summary = (
                    f"{n} dish{'es' if n != 1 else ''}: "
                    f"{counts['risky']} contain{'s' if counts['risky'] == 1 else ''} flagged ingredients, "
                    f"{counts['check']} need{'s' if counts['check'] == 1 else ''} checking, "
                    f"{counts['safe']} with no known triggers found."
                )

                # Presentation order only: worst verdict group first, stable
                # inside each group. The checker result is unchanged.
                verdict_order = {"risky": 0, "check": 1, "safe": 2}
                results.sort(key=lambda row: verdict_order[row["verdict"]])

                covered_languages = scanned[0].scan_result.languages if scanned else ()
                coverage_line = _coverage_summary(covered_languages)
                checking_for = {
                    "categories": ", ".join(_category_label(key) for key in selected),
                    "coverage_line": coverage_line,
                    "custom_terms": list(selected_custom),
                }

                # Safety net: scan the full raw text as one block. A grouping
                # error cannot hide a trigger that appears anywhere. Long text
                # is scanned in chunks so the per-input limit does not hide
                # triggers in the tail.
                safety_matches = []
                safety_coverage_warning = ""
                chunk_size = MAX_INPUT_CHARS
                for offset in range(0, len(menu_text), chunk_size):
                    chunk = menu_text[offset:offset + chunk_size]
                    try:
                        safety_result = scan_text(
                            chunk, "", source="ocr" if from_ocr else "text",
                            categories=selected,
                            hint_languages=selected_languages,
                            custom_terms=selected_custom,
                        )
                    except (TypeError, ValueError):
                        safety_result = None
                    if safety_result is None:
                        continue
                    if not safety_coverage_warning:
                        safety_coverage_warning = safety_result.coverage_warning
                    for m in safety_result.matches:
                        safety_matches.append(
                            {
                                "term": m.term,
                                "tier": TIER_LABEL.get(m.tier.value, m.tier.value),
                                "reason": m.reason,
                                "negated": m.negated,
                                "category": m.category,
                                "category_label": _category_label(m.category),
                            }
                        )

                # Show only triggers the dish rows do not already show, so
                # the safety net stays short and still catches grouping gaps.
                shown_keys = {
                    (m["category"], m["term"], m["tier"], m["negated"])
                    for row in results
                    for m in row["matches"]
                }
                safety_matches = [
                    m for m in safety_matches
                    if (m["category"], m["term"], m["tier"], m["negated"])
                    not in shown_keys
                ]

    return templates.TemplateResponse(
        request, "index.html",
        {
            "menu_text": menu_text,
            "empty": False,
            "error": error,
            "results": results,
            "summary": summary,
            "ocr": from_ocr,
            "safety_matches": safety_matches,
            "safety_coverage_warning": safety_coverage_warning,
            "counts": counts,
            "checking_for": checking_for,
            "max_upload_mb": MAX_UPLOAD_MB,
            "selected_categories": selected,
            "selected_category_names": _category_names(selected),
            "selected_languages": selected_languages,
            "category_groups": CATEGORY_GROUPS,
            "available_languages": sorted(LANGUAGES.items()),
            "profile_storage_key": profile_storage_key(current_user),
            "category_storage_key": category_storage_key(current_user),
            "current_user": current_user,
        },
    )


@app.post("/upload", response_class=HTMLResponse)
def upload(
    request: Request,
    file: UploadFile = File(...),
    engine: str = Form(default="tesseract"),
    columns: str = Form(default="auto"),
    menu_languages: list[str] = Form(default=[]),
    current_user: Optional[CurrentUser] = Depends(get_current_user),
):
    """Read a menu photo with OCR, then show a review page.

    This is a plain `def` (not `async def`) on purpose: FastAPI runs it in a
    threadpool, so the blocking Tesseract call does not freeze the event loop
    and other requests keep being served while OCR runs.
    """
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024
    data = bytearray()
    try:
        while True:
            chunk = file.file.read(65536)
            if not chunk:
                break
            if len(data) + len(chunk) > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"File is too large. The limit is {MAX_UPLOAD_MB} MB.",
                )
            data.extend(chunk)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400, detail="Could not read the upload."
        )
    finally:
        try:
            file.file.close()
        except Exception:
            pass

    if not data:
        raise HTTPException(status_code=400, detail="No file uploaded.")

    # Validate by actually opening with Pillow. Do not trust the filename or
    # the Content-Type header.
    try:
        probe = Image.open(io.BytesIO(data))
        image_format = probe.format
        probe.close()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read image. Use a JPEG, PNG, or WebP photo.",
        )

    if image_format not in ("JPEG", "PNG", "WEBP"):
        raise HTTPException(
            status_code=415,
            detail="Unsupported image type. Use JPEG, PNG, or WebP.",
        )

    try:
        with Image.open(io.BytesIO(data)) as check:
            check.verify()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read image. Use a JPEG, PNG, or WebP photo.",
        )

    columns_value = None
    if columns.strip().lower() not in ("", "auto"):
        try:
            columns_value = int(columns)
        except ValueError:
            columns_value = None

    selected_languages = _selected_languages(menu_languages)
    ocr_langs = None
    if selected_languages:
        codes = [TESSERACT_CODES[code] for code in selected_languages if code in TESSERACT_CODES]
        if codes:
            ocr_langs = "+".join(codes)

    extract_fn = ocr_module.extract_text

    try:
        ocr_result = extract_fn(
            bytes(data), engine=engine, columns=columns_value, langs=ocr_langs,
        )
    except OcrUnavailableError as error:
        message = str(error)
        if "tesseract" in message.lower():
            detail = "OCR is not available. Install Tesseract to read photos."
        else:
            detail = message
        raise HTTPException(status_code=503, detail=detail)
    except OcrBusyError as error:
        raise HTTPException(status_code=503, detail=str(error))
    except OcrError as error:
        message = str(error).lower()
        if "too large" in message or "pixels" in message:
            raise HTTPException(
                status_code=400,
                detail="The photo is too large. Use a smaller or clearer photo.",
            )
        if "no text" in message:
            raise HTTPException(
                status_code=400,
                detail="No text found in the image. Retake the photo in better light.",
            )
        if "timeout" in message or "timed out" in message:
            raise HTTPException(
                status_code=408,
                detail="Reading the photo took too long. Try a smaller image.",
            )
        raise HTTPException(
            status_code=400,
            detail=f"Could not read the text in this photo: {error}",
        )
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read the text in this photo. Try a clearer image.",
        )

    if not ocr_result.text.strip():
        raise HTTPException(
            status_code=400,
            detail="No text found in the image. Retake the photo in better light.",
        )

    return templates.TemplateResponse(
        request, "review.html",
        {
            "menu_text": ocr_result.text,
            "warnings": ocr_result.warnings,
            "mean_confidence": ocr_result.mean_confidence,
            "max_upload_mb": MAX_UPLOAD_MB,
            "selected_categories": ["allium"],
            "selected_category_names": _category_names(["allium"]),
            "selected_languages": selected_languages,
            "category_groups": CATEGORY_GROUPS,
            "available_languages": sorted(LANGUAGES.items()),
            "category_storage_key": category_storage_key(current_user),
            "current_user": current_user,
        },
    )


class ItemIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)


class ScanRequest(BaseModel):
    items: list[ItemIn] = Field(..., min_length=1, max_length=MAX_ITEMS)
    categories: list[str] = Field(default=["allium"])
    custom_terms: list[str] = Field(default_factory=list)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/scan")
def api_scan(request: ScanRequest):
    total_chars = sum(
        len(item.name) + len(item.description) for item in request.items
    )
    if total_chars > MAX_TEXT_CHARS:
        raise HTTPException(
            status_code=400, detail="Input is too long."
        )

    if not request.categories:
        raise HTTPException(
            status_code=422, detail="categories must not be empty."
        )
    try:
        selected = _selected_categories(request.categories)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    menu_items = [
        MenuItem(name=item.name, description=item.description)
        for item in request.items
    ]

    try:
        try:
            selected_custom = _normalize_custom_terms(request.custom_terms)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error))
        results = scan_menu(
            menu_items, categories=selected, custom_terms=selected_custom,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "categories": selected,
        "results": [
            {
                "name": result.item.name,
                "verdict": result.scan_result.verdict.value,
                "message": result.scan_result.message,
                "category_results": {
                    key: {
                        "verdict": value.verdict.value,
                        "matches": [
                            {
                                "term": match.term,
                                "tier": match.tier.value,
                                "reason": match.reason,
                                "negated": match.negated,
                                "category": match.category,
                                "start": match.start,
                                "end": match.end,
                            }
                            for match in value.matches
                        ],
                    }
                    for key, value in result.scan_result.category_results.items()
                },
                "matches": [
                    {
                        "term": match.term,
                        "tier": match.tier.value,
                        "reason": match.reason,
                        "negated": match.negated,
                        "category": match.category,
                        "start": match.start,
                        "end": match.end,
                    }
                    for match in result.scan_result.matches
                ],
            }
            for result in results
        ],
    }