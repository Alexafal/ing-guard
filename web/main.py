"""FastAPI app for the allium scanner."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape
from pydantic import BaseModel, Field

from allium_scanner import MenuItem, parse_menu_text, scan_menu
from .config import MAX_ITEMS, MAX_TEXT_CHARS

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
        {"menu_text": "", "empty": True, "error": None, "results": None, "summary": None},
    )


@app.post("/", response_class=HTMLResponse)
def scan_form(request: Request, menu_text: str = Form(default="")):
    menu_text = menu_text or ""
    empty = not menu_text.strip()
    error = None
    results = None
    summary = None

    if empty:
        return templates.TemplateResponse(
            request, "index.html",
            {"menu_text": menu_text, "empty": True, "error": None, "results": None, "summary": None},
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
                scanned = scan_menu(items)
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

    return templates.TemplateResponse(
        request, "index.html",
        {
            "menu_text": menu_text,
            "empty": False,
            "error": error,
            "results": results,
            "summary": summary,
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