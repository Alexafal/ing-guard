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

from .languages import LANGUAGES
from .triggers import REGISTRY

MAX_INPUT_CHARS = 5000

# If more than this share of letters use scripts we cannot read, the input
# is treated as not fully covered.
UNSUPPORTED_SCRIPT_THRESHOLD = 0.3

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

NEGATION_BEFORE = tuple(
    {cue for language in LANGUAGES.values() for cue in language.negation_before}
)
NEGATION_AFTER = tuple(
    {cue for language in LANGUAGES.values() for cue in language.negation_after}
)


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
    languages: tuple[str, ...] = ()
    coverage: str = "full"
    coverage_warning: str = ""


def _is_latin(char: str) -> bool:
    try:
        return "LATIN" in unicodedata.name(char)
    except ValueError:
        return False


def _is_unspaced_char(char: str) -> bool:
    code = ord(char)
    ranges = (
        (0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0x20000, 0x2A6DF),
        (0x3040, 0x309F), (0x30A0, 0x30FF),
        (0x0E00, 0x0E7F), (0x0E80, 0x0EFF),
        (0x1780, 0x17FF), (0x1000, 0x109F),
    )
    return any(lo <= code <= hi for lo, hi in ranges)


def _is_unspaced_text(text: str) -> bool:
    return any(_is_unspaced_char(char) for char in text)


def _char_script(char: str) -> str:
    """Return a broad script name for a character."""
    code = ord(char)
    if (0x0041 <= code <= 0x007A) or (0x00C0 <= code <= 0x024F):
        return "Latin"
    if 0x0400 <= code <= 0x04FF or 0x0500 <= code <= 0x052F:
        return "Cyrillic"
    if 0x0370 <= code <= 0x03FF:
        return "Greek"
    if 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F:
        return "Arabic"
    if 0x0590 <= code <= 0x05FF:
        return "Hebrew"
    if 0x0900 <= code <= 0x097F:
        return "Devanagari"
    if 0x0E00 <= code <= 0x0E7F:
        return "Thai"
    if 0x0E80 <= code <= 0x0EFF:
        return "Lao"
    if 0x1780 <= code <= 0x17FF:
        return "Khmer"
    if 0x1000 <= code <= 0x109F:
        return "Myanmar"
    if 0x10A0 <= code <= 0x10FF:
        return "Georgian"
    if 0x3040 <= code <= 0x309F:
        return "Hiragana"
    if 0x30A0 <= code <= 0x30FF:
        return "Katakana"
    if 0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF:
        return "Han"
    if 0xAC00 <= code <= 0xD7AF:
        return "Hangul"
    return "Other"


def _supported_scripts(languages: tuple[str, ...]) -> set[str]:
    scripts = set()
    for code in languages:
        language = LANGUAGES.get(code)
        if language is not None:
            scripts.update(language.scripts)
    return scripts


def _coverage_for(text: str, languages: tuple[str, ...]) -> tuple[str, str]:
    """Return (coverage, warning) for the input text."""
    counts: dict[str, int] = {}
    total = 0
    for char in text:
        if char.isalpha():
            script = _char_script(char)
            counts[script] = counts.get(script, 0) + 1
            total += 1

    if total == 0:
        return "full", ""

    supported = _supported_scripts(languages)
    unsupported = sum(
        count for script, count in counts.items() if script not in supported
    )
    if unsupported / total > UNSUPPORTED_SCRIPT_THRESHOLD:
        return "partial", "Language not covered: ask the kitchen."
    return "full", ""


def _normalize_char(char: str) -> str:
    """Normalize one character without changing the string length."""
    # NFKC per character, but only if the length stays 1:1.
    nfkc = unicodedata.normalize("NFKC", char)
    if len(nfkc) == 1:
        char = nfkc

    # Strip an accent only on Latin letters, and only if length stays 1.
    if _is_latin(char):
        decomposed = unicodedata.normalize("NFKD", char)
        stripped = "".join(
            part for part in decomposed if not unicodedata.combining(part)
        )
        if len(stripped) == 1:
            char = stripped

    # Lowercase only if the length stays 1.
    lowered = char.lower()
    if len(lowered) == 1:
        char = lowered

    # Hyphens join one idea, so they become spaces.
    return _DASHES.get(char, char)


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
        if _is_unspaced_text(normalized):
            pattern = re.compile(re.escape(normalized))
        else:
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
        if _is_unspaced_text(normalized):
            pattern = re.compile(re.escape(normalized))
        else:
            pattern = re.compile(r"\b" + re.escape(normalized) + r"\b")
        spans = [(match.start(), match.end()) for match in pattern.finditer(remaining)]
        remaining = _mask_spans(remaining, spans)
    return remaining


def _is_negated(text: str, start: int, end: int) -> bool:
    """Check negation for one match occurrence in normalized text."""
    term = text[start:end]
    if _is_unspaced_text(term):
        window = text[max(0, start - 8):start]
        if any(cue in window for cue in NEGATION_BEFORE):
            return True
        after = text[end:end + 8]
        if any(cue in after for cue in NEGATION_AFTER):
            return True
        return False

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
        return f"Flagged ingredient found: {terms}. Verify with the kitchen."

    if verdict is Verdict.CHECK:
        if active:
            terms = _unique_terms(active)
            message = f"Possible trigger: {terms}. Verify with the kitchen."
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


CUSTOM_MAX_TERMS = 30
CUSTOM_MAX_LEN = 40


def _normalize_custom_terms(custom_terms) -> tuple[str, ...]:
    """Validate and normalize user-supplied custom flag terms."""
    if custom_terms is None:
        return ()
    if isinstance(custom_terms, str):
        custom_terms = [custom_terms]
    selected = []
    for raw in custom_terms:
        if not isinstance(raw, str):
            raise ValueError(
                "Custom terms must be strings."
            )
        term = raw.strip()
        if not term:
            raise ValueError("Custom terms must not be empty.")
        if len(term) > CUSTOM_MAX_LEN:
            raise ValueError(
                f"Custom term is too long ({len(term)} chars). "
                f"The limit is {CUSTOM_MAX_LEN} characters."
            )
        if any(
            unicodedata.category(char).startswith("C") for char in term
        ):
            raise ValueError("Custom terms must not contain control characters.")
        if term not in selected:
            selected.append(term)
    if len(selected) > CUSTOM_MAX_TERMS:
        raise ValueError(
            f"Too many custom terms ({len(selected)}). "
            f"The limit is {CUSTOM_MAX_TERMS}."
        )
    return tuple(selected)


def _scan_custom_terms(text: str, custom_terms: tuple[str, ...]) -> tuple[Match, ...]:
    """Match user terms as DIRECT-tier flags. Never compiles user input."""
    found_hits = []
    remaining = text
    for term in custom_terms:
        normalized = _normalize(term)
        if not normalized.strip():
            continue
        if _is_unspaced_text(normalized):
            pattern = re.compile(re.escape(normalized))
        else:
            pattern = re.compile(
                r"(?<!\w)" + re.escape(normalized) + r"(?!\w)"
            )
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
                        tier=Tier.DIRECT,
                        reason="your custom term",
                        category="custom",
                        negated=negated,
                        start=start,
                        end=end,
                    ),
                )
            )
        remaining = _mask_spans(remaining, spans)
    found_hits.sort(key=lambda item: item[0])
    return tuple(match for _start, match in found_hits)


def scan(
    dish: str,
    description: str = "",
    source: str = "text",
    categories=("allium",),
    hint_languages=(),
    custom_terms=(),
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
    custom = _normalize_custom_terms(custom_terms)
    text = _normalize(combined)
    category_results = {}
    all_matches = []

    for category_key in selected:
        result = _scan_one_category(text, category_key)
        category_results[category_key] = result
        all_matches.extend(result.matches)

    if custom:
        custom_matches = _scan_custom_terms(text, custom)
        custom_verdict = _decide_verdict(custom_matches)
        category_results["custom"] = CategoryResult(
            category="custom", verdict=custom_verdict, matches=custom_matches,
        )
        all_matches.extend(custom_matches)

    all_matches.sort(key=lambda match: match.start)
    matches = tuple(all_matches)

    verdict = max(
        (result.verdict for result in category_results.values()),
        key=_verdict_rank,
    )
    languages = []
    for category_key in selected:
        for language in REGISTRY[category_key].languages:
            if language not in languages:
                languages.append(language)
    languages = tuple(languages)
    # Optional menu-language hint only widens the coverage check (warnings).
    # It never changes matching. Unknown codes are ignored.
    coverage_languages = list(languages)
    if isinstance(hint_languages, str):
        hint_languages = (hint_languages,)
    for code in hint_languages or ():
        if code in LANGUAGES and code not in coverage_languages:
            coverage_languages.append(code)
    coverage, coverage_warning = _coverage_for(combined, tuple(coverage_languages))
    if coverage == "partial":
        verdict = max(verdict, Verdict.CHECK, key=_verdict_rank)
    message = _build_message(verdict, matches)
    if coverage == "partial":
        message = coverage_warning if not matches else message + " " + coverage_warning
    return ScanResult(
        verdict=verdict,
        matches=matches,
        text=combined,
        message=message,
        source=source,
        category_results=category_results,
        languages=languages,
        coverage=coverage,
        coverage_warning=coverage_warning,
    )
