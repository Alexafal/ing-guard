"""Scan a dish name and description for allium triggers.

Tiers:
- DIRECT: the ingredient itself is an allium -> RISKY.
- HIDDEN: a sauce, base, or stock that often contains allium -> CHECK.
- CONTEXT: the dish type alone cannot prove or rule out allium -> CHECK.

LIKELY_SAFE means "No known triggers found". It is not a safety guarantee.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import Enum

from .triggers import CONTEXT, DIRECT, HIDDEN, NEGATION_AFTER, NEGATION_BEFORE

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
    negated: bool = False
    start: int = 0
    end: int = 0


@dataclass(frozen=True)
class ScanResult:
    verdict: Verdict
    matches: tuple[Match, ...]
    text: str
    message: str
    source: str = "text"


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


def _build_patterns() -> tuple:
    """Compile one regex per trigger, longest terms first."""
    entries = [(term, Tier.DIRECT, "allium ingredient") for term in DIRECT]
    entries += [(term, Tier.HIDDEN, reason) for term, reason in HIDDEN.items()]
    entries += [(term, Tier.CONTEXT, reason) for term, reason in CONTEXT.items()]

    compiled = []
    for term, tier, reason in entries:
        normalized = _normalize(term)
        # Optional plural: "leek" -> "leeks", "spice" -> "spices".
        pattern = re.compile(r"\b" + re.escape(normalized) + r"(?:es|s)?\b")
        compiled.append((normalized, pattern, term, tier, reason))

    compiled.sort(key=lambda item: len(item[0]), reverse=True)
    return tuple(compiled)


_PATTERNS = _build_patterns()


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


def _mask_spans(text: str, spans: list) -> str:
    """Replace matched characters with spaces so shorter terms cannot re-match."""
    if not spans:
        return text
    chars = list(text)
    for start, end in spans:
        chars[start:end] = " " * (end - start)
    return "".join(chars)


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


def scan(dish: str, description: str = "", source: str = "text") -> ScanResult:
    """Scan a dish name and an optional description for allium triggers."""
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

    text = _normalize(combined)
    remaining = text
    found_hits = []

    for _normalized, pattern, term, tier, reason in _PATTERNS:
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
    message = _build_message(verdict, matches)
    return ScanResult(
        verdict=verdict, matches=matches, text=combined, message=message, source=source
    )
