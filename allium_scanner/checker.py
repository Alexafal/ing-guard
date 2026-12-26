"""Scan a dish name and description for strict-ingredient triggers.

Tiers:
- DIRECT: the ingredient itself is in the category -> RISKY.
- HIDDEN: a sauce, base, or stock that often contains it -> CHECK.
- CONTEXT: the dish type alone cannot prove or rule it out -> CHECK.

LIKELY_SAFE means "No known triggers found". It is not a safety guarantee.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum

from .triggers import REGISTRY

MAX_INPUT_CHARS = 5000

# Hyphens join one idea ("garlic-free"), so they become spaces during
# normalization. Commas and other punctuation stay, so the negation window
# cannot jump over them.
_DASHES = {
    "-": " ",
    "\u2010": " ",  # hyphen
    "\u2011": " ",  # non-breaking hyphen
    "\u2013": " ",  # en dash
    "\u2014": " ",  # em dash
    "\u2212": " ",  # minus sign
}

# Anything that is not a lowercase letter, digit, or space splits the
# "words before" window (for example a comma).
_WORD_SPLIT = re.compile(r"[^a-z0-9\s]+")

NEGATION_BEFORE = ("no", "without", "sans", "sin", "tanpa", "bebas")
NEGATION_AFTER = ("free",)


class Verdict(Enum):
    RISKY = "RISKY"
    CHECK = "CHECK"
    LIKELY_SAFE = "LIKELY_SAFE"


class Tier(Enum):
    DIRECT = "DIRECT"
    HIDDEN = "HIDDEN"
    CONTEXT = "CONTEXT"


@dataclass(frozen=True)
class Match:
    term: str
    tier: Tier
    reason: str
    category: str = "allium"
    negated: bool = False
    start: int = 0
    end: int = 0


@dataclass(frozen=True)
class CategoryResult:
    category: str
    verdict: Verdict
    matches: tuple[Match, ...] = ()


@dataclass(frozen=True)
class ScanResult:
    verdict: Verdict
    matches: tuple[Match, ...]
    text: str
    message: str
    source: str = "text"
    category_results: dict[str, CategoryResult] = field(default_factory=dict)


def _normalize_char(char: str) -> str:
    """Normalize one character without changing the string length."""
    # Strip an accent only if it keeps the character count at one.
    decomposed = unicodedata.normalize("NFKD", char)
    stripped = "".join(
        part for part in decomposed if not unicodedata.combining(part)
    )
    if len(stripped) != 1:
        stripped = char

    # Lowercase only if it keeps the character count at one.
    lowered = stripped.lower()
    if len(lowered) != 1:
        lowered = char

    # Hyphens join one idea, so they become spaces.
    return _DASHES.get(lowered, lowered)


def _normalize(text: str) -> str:
    """Normalize text one character at a time, keeping the length.

    Offsets found in the normalized text then point into the original text.
    """
    return "".join(_normalize_char(char) for char in text)


def _mask_spans(text: str, spans: list) -> str:
    """Replace matched characters with spaces so shorter terms cannot re-match."""
    if not spans:
        return text
    chars = list(text)
    for start, end in spans:
        chars[start:end] = " " * (end - start)
    return "".join(chars)


def _compile_category(category_key: str) -> tuple:
    """Compile one regex per trigger for one category, longest terms first."""
    category = REGISTRY[category_key]
    entries = []

    direct_reason = (
        "allium ingredient" if category_key == "allium"
        else f"{category.label} ingredient"
    )
    entries += [(term, Tier.DIRECT, direct_reason) for term in category.direct]
    entries += [
        (term, Tier.HIDDEN, reason)
        for term, reason in category.hidden.items()
    ]
    entries += [
        (term, Tier.CONTEXT, reason)
        for term, reason in category.context.items()
    ]

    compiled = []
    for term, tier, reason in entries:
        normalized = _normalize(term)
        pattern = re.compile(r"\b" + re.escape(normalized) + r"(?:es|s)?\b")
        compiled.append((normalized, pattern, term, tier, reason, category_key))

    compiled.sort(key=lambda item: len(item[0]), reverse=True)
    return tuple(compiled)


_COMPILED: dict[str, tuple] = {}


def _patterns_for(category_key: str) -> tuple:
    if category_key not in _COMPILED:
        _COMPILED[category_key] = _compile_category(category_key)
    return _COMPILED[category_key]


def _apply_exclusions(text: str, exclusions: tuple) -> str:
    """Mask exclusion phrases before matching in one category."""
    remaining = text
    for phrase in exclusions:
        normalized = _normalize(phrase)
        pattern = re.compile(r"\b" + re.escape(normalized) + r"\b")
        spans = [(match.start(), match.end()) for match in pattern.finditer(remaining)]
        remaining = _mask_spans(remaining, spans)
    return remaining


def _is_negated(text: str, start: int, end: int) -> bool:
    """Check negation for one match occurrence in normalized text."""
    before = _WORD_SPLIT.split(text[:start])[-1]
    words_before = before.split()[-2:]
    if any(word in NEGATION_BEFORE for word in words_before):
        return True

    after = text[end:]
    if re.match(r"\s*free\b", after):
        return True
    return False


def _unique_terms(matches: list) -> str:
    terms = []
    for match in matches:
        if match.term not in terms:
            terms.append(match.term)
    return ", ".join(terms)


def _decide_verdict(matches: tuple) -> Verdict:
    active = [match for match in matches if not match.negated]
    tiers = {match.tier for match in active}
    if Tier.DIRECT in tiers:
        return Verdict.RISKY
    if Tier.HIDDEN in tiers or Tier.CONTEXT in tiers:
        return Verdict.CHECK
    if matches:
        # Only negated matches: the menu makes a claim we cannot verify.
        return Verdict.CHECK
    return Verdict.LIKELY_SAFE


def _build_message(verdict: Verdict, matches: tuple) -> str:
    active = [match for match in matches if not match.negated]
    negated = [match for match in matches if match.negated]

    if verdict is Verdict.RISKY:
        direct = [match for match in active if match.tier is Tier.DIRECT]
        terms = _unique_terms(direct)
        return f"Direct allium ingredient found: {terms}. Verify with the kitchen."

    if verdict is Verdict.CHECK:
        if active:
            terms = _unique_terms(active)
            message = f"Possible allium trigger: {terms}. Verify with the kitchen."
            if negated:
                message += (
                    f" Menu also claims no {_unique_terms(negated)}, which is not proof."
                )
            return message
        return f"Menu claims no {_unique_terms(negated)}; verify with the kitchen."

    return "No known triggers found. Not a guarantee: verify with the kitchen."


def _verdict_rank(verdict: Verdict) -> int:
    return {Verdict.LIKELY_SAFE: 0, Verdict.CHECK: 1, Verdict.RISKY: 2}[verdict]


def _scan_one_category(text: str, category_key: str) -> CategoryResult:
    category = REGISTRY[category_key]
    remaining = _apply_exclusions(text, category.exclusions)
    found_hits = []

    for _normalized, pattern, term, tier, reason, _key in _patterns_for(category_key):
        spans = []
        for found in pattern.finditer(remaining):
            start, end = found.span()
            spans.append((start, end))
            negated = _is_negated(text, start, end)
            found_hits.append(
                (
                    start,
                    Match(
                        term=term,
                        tier=tier,
                        reason=reason,
                        category=category_key,
                        negated=negated,
                        start=start,
                        end=end,
                    ),
                )
            )
        remaining = _mask_spans(remaining, spans)

    found_hits.sort(key=lambda item: item[0])
    matches = tuple(match for _start, match in found_hits)
    verdict = _decide_verdict(matches)
    return CategoryResult(category=category_key, verdict=verdict, matches=matches)


def _normalize_categories(categories) -> tuple[str, ...]:
    if categories is None:
        categories = ("allium",)
    if isinstance(categories, str):
        categories = (categories,)
    selected = []
    for category in categories:
        if category not in selected:
            selected.append(category)

    if not selected:
        raise ValueError("No categories selected. Choose at least one category.")

    unknown = [category for category in selected if category not in REGISTRY]
    if unknown:
        valid = ", ".join(sorted(REGISTRY))
        raise ValueError(
            "Unknown categories: " + ", ".join(unknown) +
            ". Valid categories: " + valid + "."
        )
    return tuple(selected)


def scan(
    dish: str,
    description: str = "",
    source: str = "text",
    categories=("allium",),
) -> ScanResult:
    """Scan a dish name and an optional description for strict-ingredient triggers."""
    for name, value in (("dish", dish), ("description", description)):
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string, got {type(value).__name__}.")

    parts = [part.strip() for part in (dish, description) if part.strip()]
    if not parts:
        raise ValueError("Nothing to scan: give a dish name or a description.")

    combined = ", ".join(parts)
    if len(combined) > MAX_INPUT_CHARS:
        raise ValueError(
            f"Input is too long ({len(combined)} characters). "
            f"The limit is {MAX_INPUT_CHARS} characters."
        )

    selected = _normalize_categories(categories)
    text = _normalize(combined)
    category_results = {}
    all_matches = []

    for category_key in selected:
        result = _scan_one_category(text, category_key)
        category_results[category_key] = result
        all_matches.extend(result.matches)

    all_matches.sort(key=lambda match: match.start)
    matches = tuple(all_matches)

    verdict = max(
        (result.verdict for result in category_results.values()),
        key=_verdict_rank,
    )
    message = _build_message(verdict, matches)
    return ScanResult(
        verdict=verdict,
        matches=matches,
        text=combined,
        message=message,
        source=source,
        category_results=category_results,
    )
