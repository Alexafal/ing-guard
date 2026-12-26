"""Batch scanning helpers for whole menus."""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from typing import List

from .checker import ScanResult, Verdict, scan

MAX_ITEMS = 200

_PRICE_PATTERNS = (
    re.compile(r"\s*Rp\s*[\d][\d.,]*\s*$", re.IGNORECASE),
    re.compile(r"\s*\$\s*[\d][\d.,]*\s*$"),
    re.compile(r"\s*\d+(?:\.\d+)?k\s*$", re.IGNORECASE),
    re.compile(r"\s*\d{2,}(?:\.\d+)?\s*$"),
)


def _is_gibberish(name: str) -> bool:
    """Drop OCR junk like phone numbers, headers, and symbol runs."""
    letters = sum(1 for char in name if char.isalpha())
    if letters < 3:
        return True
    if letters / max(len(name), 1) < 0.4:
        return True
    # Drop phone numbers and URLs.
    if any(token in name.lower() for token in ("http", ".com", "www")):
        return True
    if sum(1 for ch in name if ch.isdigit()) >= 4:
        return True
    # Drop lines with no vowel (usually OCR junk). Only apply to Latin
    # script text; other scripts (Thai, Chinese, ...) have no aeiou.
    if any(ch.isalpha() and "LATIN" in unicodedata.name(ch, "") for ch in name):
        if not any(ch in "aeiou" for ch in name.lower()):
            return True
    # Drop common menu section headers.
    headers = {
        "appetizers", "appetiser", "soups", "desserts", "beverages",
        "sides", "entrees", "mains", "specials", "menu",
    }
    if name.strip().lower() in headers:
        return True
    return False


@dataclass
class MenuItem:
    name: str
    description: str = ""


@dataclass
class ItemResult:
    item: MenuItem
    scan_result: ScanResult


def _strip_price(text: str) -> str:
    """Remove a trailing price from a string. Simple and limited."""
    result = text.strip()
    for pattern in _PRICE_PATTERNS:
        result = pattern.sub("", result).strip()
    return result


def _split_name_desc(line: str):
    """Split 'Name - desc' or 'Name: desc' on one line."""
    line = re.sub(r"\s+", " ", line.strip())
    line = _strip_price(line)
    for separator in (" - ", ": ", " – "):
        if separator in line:
            name, desc = line.split(separator, 1)
            return name.strip(), _strip_price(desc.strip())
    return line.strip(), ""


def scan_menu(
    items: List[MenuItem],
    source: str = "text",
    categories=("allium",),
    hint_languages=(),
    custom_terms=(),
) -> List[ItemResult]:
    """Scan many menu items. One bad item does not crash the whole scan."""
    if len(items) > MAX_ITEMS:
        raise ValueError(
            f"Too many items ({len(items)}). The limit is {MAX_ITEMS}."
        )

    results = []
    for item in items:
        try:
            scan_result = scan(
                item.name, item.description, source=source,
                categories=categories, hint_languages=hint_languages,
                custom_terms=custom_terms,
            )
        except Exception as error:
            combined = ", ".join(
                part for part in (item.name.strip(), item.description.strip()) if part
            )
            scan_result = ScanResult(
                verdict=Verdict.CHECK,
                matches=(),
                text=combined,
                message=f"Could not scan this item: {error}",
                source=source,
            )
        results.append(ItemResult(item=item, scan_result=scan_result))
    return results


def parse_menu_text(text: str) -> List[MenuItem]:
    """Parse pasted menu text into MenuItem objects.

    Rules (kept simple):
    - A blank line separates dishes.
    - In a block, line 1 is the name; the rest is the description.
    - A single line can use 'Name - description' or 'Name: description'.
    - Trailing prices are stripped.
    """
    text = text.strip()
    if not text:
        return []

    # When the text has no blank lines (common in OCR output, where each
    # line is one dish), treat every non-empty line as its own item.
    if "\n\n" not in text and "\r\n\r\n" not in text:
        items = []
        for line in text.splitlines():
            line = re.sub(r"\s+", " ", line.strip())
            if not line:
                continue
            name, description = _split_name_desc(line)
            if name and not _is_gibberish(name):
                items.append(MenuItem(name=name, description=description))
        return items

    items = []
    for block in re.split(r"\n\s*\n", text):
        lines = [
            re.sub(r"\s+", " ", line.strip())
            for line in block.splitlines()
            if line.strip()
        ]
        if not lines:
            continue

        name, description = _split_name_desc(lines[0])
        if len(lines) > 1:
            rest = " ".join(lines[1:])
            description = (description + " " + rest).strip() if description else rest
            description = _strip_price(description)

        if name and not _is_gibberish(name):
            items.append(MenuItem(name=name, description=description))
    return items


def load_menu_csv(path: str) -> List[MenuItem]:
    """Load a CSV file with columns 'name' and 'description'."""
    items = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            items.append(
                MenuItem(
                    name=(row.get("name") or "").strip(),
                    description=(row.get("description") or "").strip(),
                )
            )
    return items
