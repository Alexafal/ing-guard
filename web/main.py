"""FastAPI app for the allium scanner."""

from __future__ import annotations

from pathlib import Path

import io

from PIL import Image

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape
from pydantic import BaseModel, Field

from allium_scanner import MenuItem, parse_menu_text, scan_menu
from allium_scanner.checker import scan as scan_text
from allium_scanner.ocr import OcrError, OcrUnavailableError
import allium_scanner.ocr as ocr_module
from .config import MAX_ITEMS, MAX_TEXT_CHARS, MAX_UPLOAD_MB

app = FastAPI(title="Allium scanner")

_BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(_BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(_BASE_DIR / "static")), name="static")

VERDICT_LABEL = {
    "RISKY": "Contains allium",
    "CHECK": "Check with kitchen",
    "LIKELY_SAFE": "No known triggers found",
}
VERDICT_KEY = {"RISKY": "risky", "CHECK": "check", "LIKELY_SAFE": "safe"}
TIER_LABEL = {"DIRECT": "Direct", "HIDDEN": "Often hidden", "CONTEXT": "Depends on recipe"}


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


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request, "index.html",
        {
            "menu_text": "", "empty": True, "error": None, "results": None,
            "summary": None, "ocr": False, "max_upload_mb": MAX_UPLOAD_MB,
        },
    )


@app.post("/", response_class=HTMLResponse)
def scan_form(request: Request, menu_text: str = Form(default=""), ocr: str = Form(default="")):
    menu_text = menu_text or ""
    empty = not menu_text.strip()
    from_ocr = ocr.strip().lower() in ("1", "true", "yes", "on")
    error = None
    results = None
    summary = None
    safety_matches = []

    if empty:
        return templates.TemplateResponse(
            request, "index.html",
            {
                "menu_text": menu_text, "empty": True, "error": None,
                "results": None, "summary": None, "ocr": False,
                "safety_matches": [], "max_upload_mb": MAX_UPLOAD_MB,
            },
        )

    items = parse_menu_text(menu_text)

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
                scanned = scan_menu(items, source="ocr" if from_ocr else "text")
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
                            }
                        )
                    results.append(
                        {
                            "name": r.item.name,
                            "verdict": key,
                            "verdict_label": VERDICT_LABEL[verdict],
                            "marker": key,
                            "text_html": highlight_text(r.scan_result.text, r.scan_result.matches),
                            "matches": matches,
                        }
                    )
                n = len(results)
                summary = (
                    f"{n} dish{'es' if n != 1 else ''}: "
                    f"{counts['risky']} contain{'s' if counts['risky'] == 1 else ''} allium, "
                    f"{counts['check']} need checking, "
                    f"{counts['safe']} no known triggers found."
                )

                # Safety net: scan the full raw text as one block. A grouping
                # error cannot hide a trigger that appears anywhere.
                safety_matches = []
                try:
                    safety_result = scan_text(
                        menu_text, "", source="ocr" if from_ocr else "text"
                    )
                except (TypeError, ValueError):
                    safety_result = None
                if safety_result is not None:
                    for m in safety_result.matches:
                        safety_matches.append(
                            {
                                "term": m.term,
                                "tier": TIER_LABEL.get(m.tier.value, m.tier.value),
                                "reason": m.reason,
                                "negated": m.negated,
                            }
                        )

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
            "max_upload_mb": MAX_UPLOAD_MB,
        },
    )


@app.post("/upload", response_class=HTMLResponse)
def upload(request: Request, file: UploadFile = File(...), engine: str = Form(default="tesseract"), columns: str = Form(default="auto")):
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

    extract_fn = ocr_module.extract_text
    global_fn = globals().get("extract_text")
    if callable(global_fn) and global_fn is not extract_fn:
        extract_fn = global_fn

    try:
        ocr_result = extract_fn(bytes(data), engine=engine, columns=columns_value)
    except OcrUnavailableError as error:
        message = str(error)
        if "tesseract" in message.lower():
            detail = "OCR is not available. Install Tesseract to read photos."
        else:
            detail = message
        raise HTTPException(status_code=503, detail=detail)
    except OcrError as error:
        message = str(error).lower()
        if "too large" in message or "pixels" in message:
            raise HTTPException(
                status_code=400,
                detail="Image is too large. Try a smaller photo.",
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
        },
    )


class ItemIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)


class ScanRequest(BaseModel):
    items: list[ItemIn] = Field(..., min_length=1, max_length=MAX_ITEMS)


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

    menu_items = [
        MenuItem(name=item.name, description=item.description)
        for item in request.items
    ]

    try:
        results = scan_menu(menu_items)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "results": [
            {
                "name": result.item.name,
                "verdict": result.scan_result.verdict.value,
                "message": result.scan_result.message,
                "matches": [
                    {
                        "term": match.term,
                        "tier": match.tier.value,
                        "reason": match.reason,
                        "negated": match.negated,
                        "start": match.start,
                        "end": match.end,
                    }
                    for match in result.scan_result.matches
                ],
            }
            for result in results
        ]
    }