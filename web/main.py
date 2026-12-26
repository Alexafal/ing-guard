"""FastAPI app for the allium scanner."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from allium_scanner import MenuItem, scan_menu
from .config import MAX_ITEMS, MAX_TEXT_CHARS

app = FastAPI(title="Allium scanner")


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
