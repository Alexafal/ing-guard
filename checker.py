"""Scan one dish description for exclusion triggers.

Levels:
- RISKY: a direct ingredient term was found.
- CHECK: a hidden carrier, cross-contact phrase, ambiguous word, or menu claim.
- LIKELY_SAFE: nothing on the active lists matched ("No known triggers found").

A menu claim such as "garlic-free" never clears a real hit, and it is not
proof on its own. Every result includes a disclaimer. This is not a
medical guarantee.
"""

from __future__ import annotations

import re
import unicodedata

from triggers import CROSS_CONTACT_TERMS, TRIGGERS

DISCLAIMER = (
    "Not a medical guarantee. Verify with staff, especially for severe "
    "allergies and shared fryers or prep surfaces."
)

# Hyphens join a real phrase ("garlic-free"). Commas and slashes separate
# items, so they must not become the same space a hyphen becomes.
_DASH_TO_SPACE = str.maketrans({"-": " ", "‐": " ", "‑": " ", "–": " ", "—": " ", "−": " "})

# Absence phrases are built from each term. "garlic-free" becomes "garlic free"
# after normalize_text(), so the template uses a space.
_CLAIM_TEMPLATES = (
    "{term} free",
    "no {term}",
    "without {term}",
    "free from {term}",
    "free of {term}",
)


def normalize_text(text: str) -> str:
    """Lowercase, drop accents, and split punctuation into two kinds.

    Hyphens become spaces, so "garlic-free" and "garlic free" match the
    same phrase. Commas, slashes, and similar marks become "|", so
    "garlic, free-range" stays two items and does not look like "garlic-free".
    """
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    lowered = without_marks.lower().translate(_DASH_TO_SPACE)
    lowered = re.sub(r"\s+", " ", lowered)
    cleaned = re.sub(r"[^a-z0-9 ]+", "|", lowered)
    cleaned = re.sub(r" *\| *", "|", cleaned)
    cleaned = re.sub(r"\|+", "|", cleaned)
    cleaned = re.sub(r" +", " ", cleaned)
    return cleaned.strip("|").strip()


def check_text(text, exclusions) -> dict:
    """Scan dish text against category ids such as ["allium", "shellfish"].

    Pass a list or tuple of ids. A plain string is rejected: Python would
    otherwise loop over the letters in "allium".
    """
    category_ids = _validate_exclusions(exclusions)

    if text is None:
        return _result("LIKELY_SAFE", "No known triggers found")
    if not isinstance(text, str):
        return _result(
            "CHECK",
            "Dish text was not text, so it was not scanned.",
        )

    normalized = normalize_text(text)
    if not normalized:
        return _result("LIKELY_SAFE", "No known triggers found")

    claims, masked = _find_claims(normalized, category_ids)
    hits = []
    notes = []
    for category_id in category_ids:
        category_hits, category_notes = _category_hits(masked, category_id)
        hits.extend(category_hits)
        notes.extend(category_notes)

    hits.extend(_cross_contact_hits(masked))
    hits = _dedupe_hits(hits)
    level = _level(hits, claims)
    summary = _summarize(hits, claims, notes, level)
    return _result(level, summary, hits, claims)


def _validate_exclusions(exclusions) -> list[str]:
    valid_ids = ", ".join(TRIGGERS)
    if exclusions is None:
        raise ValueError(
            "exclusions is required. Pass a list of ids, for example "
            f"['allium']. Valid ids: {valid_ids}."
        )
    if isinstance(exclusions, str):
        raise TypeError(
            "exclusions must be a list of category ids, not a string. "
            "Use ['allium'], not 'allium'."
        )
    category_ids = list(exclusions)
    if not category_ids:
        raise ValueError(
            "exclusions must contain at least one category id. "
            f"Valid ids: {valid_ids}."
        )

    unknown = [category_id for category_id in category_ids if category_id not in TRIGGERS]
    if unknown:
        raise ValueError(
            f"Unknown exclusion(s): {unknown}. Valid ids: {valid_ids}."
        )

    unique_ids = []
    for category_id in category_ids:
        if category_id not in unique_ids:
            unique_ids.append(category_id)
    return unique_ids


def _result(level, summary, hits=None, claims=None) -> dict:
    return {
        "level": level,
        "summary": summary,
        "hits": hits or [],
        "claims": claims or [],
        "disclaimer": DISCLAIMER,
    }


def _find_claims(text: str, category_ids: list[str]) -> tuple[list[str], str]:
    """Return claim labels and text with those spans blanked out.

    Blanking stops "garlic" inside "garlic-free" from becoming a direct hit.
    A later, separate "garlic" in the same sentence is still visible.
    """
    found = []
    seen_phrases = set()
    for category_id in category_ids:
        for phrase in _claim_phrases(category_id):
            if phrase in seen_phrases:
                continue
            seen_phrases.add(phrase)
            for start, end in _find_spans(text, phrase):
                found.append({"_start": start, "_end": end, "phrase": phrase})

    kept = _keep_longest(found, same_bucket=False)
    claims = []
    for hit in sorted(kept, key=lambda item: item["_start"]):
        label = _display_claim(hit["phrase"])
        if label not in claims:
            claims.append(label)
    masked = _mask_spans(text, [(hit["_start"], hit["_end"]) for hit in kept])
    return claims, masked


def _claim_phrases(category_id: str) -> list[str]:
    category = TRIGGERS[category_id]
    skip_bases = {
        normalize_text(base) for base in category.get("ambiguous_bases", [])
    }
    terms = [
        *category.get("direct", []),
        *category.get("hidden", []),
        *category.get("claim_terms", []),
    ]
    phrases = []
    for term in terms:
        normalized_term = normalize_text(term)
        if not normalized_term or normalized_term in skip_bases:
            continue
        for template in _CLAIM_TEMPLATES:
            phrases.append(template.format(term=normalized_term))
    return phrases


def _display_claim(phrase: str) -> str:
    if phrase.endswith(" free"):
        return phrase[:-5] + "-free"
    return phrase


def _category_hits(text: str, category_id: str) -> tuple[list[dict], list[str]]:
    category = TRIGGERS[category_id]
    working = _mask_phrases(text, category.get("ignore_phrases", []))

    ambiguous_terms = []
    for base in category.get("ambiguous_bases", []):
        normalized_base = normalize_text(base)
        for template in _CLAIM_TEMPLATES:
            phrase = template.format(term=normalized_base)
            # "lactose free" is displayed as "lactose-free".
            ambiguous_terms.append(_display_claim(phrase))

    ambiguous_hits = _match_terms(working, category_id, ambiguous_terms, "hidden")
    notes = []
    if ambiguous_hits and category.get("ambiguous_note"):
        notes.append(category["ambiguous_note"])
    working = _mask_spans(
        working,
        [(hit["_start"], hit["_end"]) for hit in ambiguous_hits],
    )

    direct_hits = _match_terms(working, category_id, category.get("direct", []), "direct")
    hidden_hits = _match_terms(working, category_id, category.get("hidden", []), "hidden")
    hits = direct_hits + _keep_longest(ambiguous_hits + hidden_hits)
    return hits, notes


def _cross_contact_hits(text: str) -> list[dict]:
    return _match_terms(text, "cross_contact", CROSS_CONTACT_TERMS, "hidden")


def _match_terms(text: str, category_id: str, terms: list[str], kind: str) -> list[dict]:
    found = []
    for term in terms:
        phrase = normalize_text(term)
        if not phrase:
            continue
        for start, end in _find_spans(text, phrase):
            found.append(
                {
                    "category": category_id,
                    "term": term,
                    "kind": kind,
                    "_start": start,
                    "_end": end,
                }
            )
    return _keep_longest(found)


def _find_spans(text: str, phrase: str) -> list[tuple[int, int]]:
    """Match a whole word or phrase, not a piece of a longer word.

    \\b is a word boundary. It is why "egg" does not match "eggplant"
    and "pea" does not match inside "peanut" (we search "peanut" itself).
    re.escape makes a term like "soy sauce" safe to drop into the pattern.
    """
    pattern = rf"\b{re.escape(phrase)}\b"
    return [(match.start(), match.end()) for match in re.finditer(pattern, text)]


def _mask_phrases(text: str, phrases: list[str]) -> str:
    spans = []
    for phrase in phrases:
        normalized = normalize_text(phrase)
        if normalized:
            spans.extend(_find_spans(text, normalized))
    return _mask_spans(text, _keep_span_longest(spans))


def _mask_spans(text: str, spans: list[tuple[int, int]]) -> str:
    if not spans:
        return text
    characters = list(text)
    for start, end in spans:
        for index in range(start, end):
            characters[index] = " "
    return "".join(characters)


def _keep_span_longest(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Drop a shorter span that sits inside a longer ignored phrase."""
    ordered = sorted(spans, key=lambda span: (span[1] - span[0], span[0]), reverse=True)
    kept = []
    for start, end in ordered:
        if any(start < prev_end and prev_start < end for prev_start, prev_end in kept):
            continue
        kept.append((start, end))
    return kept


def _keep_longest(found: list[dict], same_bucket: bool = True) -> list[dict]:
    """Keep the longer hit when two hits in the same bucket overlap.

    "green onion" and "onion" are the same category and kind, so only
    "green onion" is reported. Soy sauce as soy and soy sauce as gluten
    are different categories, so both stay.
    """
    ordered = sorted(
        found,
        key=lambda hit: (hit["_end"] - hit["_start"], hit["_start"]),
        reverse=True,
    )
    kept = []
    for hit in ordered:
        if any(_overlaps(hit, previous) and _same_bucket(hit, previous, same_bucket) for previous in kept):
            continue
        kept.append(hit)
    return kept


def _same_bucket(hit: dict, previous: dict, same_bucket: bool) -> bool:
    if not same_bucket:
        return True
    return hit["category"] == previous["category"] and hit["kind"] == previous["kind"]


def _overlaps(hit: dict, previous: dict) -> bool:
    return hit["_start"] < previous["_end"] and previous["_start"] < hit["_end"]


def _dedupe_hits(hits: list[dict]) -> list[dict]:
    unique = []
    seen = set()
    for hit in sorted(hits, key=lambda item: item["_start"]):
        key = (hit["category"], hit["term"], hit["kind"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(
            {
                "category": hit["category"],
                "term": hit["term"],
                "kind": hit["kind"],
            }
        )
    return unique


def _level(hits: list[dict], claims: list[str]) -> str:
    if any(hit["kind"] == "direct" for hit in hits):
        return "RISKY"
    if hits or claims:
        return "CHECK"
    return "LIKELY_SAFE"


def _summarize(hits: list[dict], claims: list[str], notes: list[str], level: str) -> str:
    if level == "LIKELY_SAFE":
        return "No known triggers found"

    direct = [hit for hit in hits if hit["kind"] == "direct"]
    hidden = [hit for hit in hits if hit["kind"] == "hidden"]
    parts = []
    if direct:
        parts.append("Direct mention: " + _group(direct))
    if hidden:
        parts.append("Needs a check: " + _group(hidden))
    if claims:
        claim_text = ", ".join(claims)
        if hits:
            parts.append(f"Menu also claims: {claim_text}")
        else:
            parts.append(f"Menu claim needs verification: {claim_text}")

    summary = ". ".join(parts)
    if notes:
        summary = f"{summary}. {' '.join(notes)}"
    return summary


def _group(hits: list[dict]) -> str:
    grouped = {}
    order = []
    for hit in hits:
        category_id = hit["category"]
        if category_id not in grouped:
            grouped[category_id] = []
            order.append(category_id)
        if hit["term"] not in grouped[category_id]:
            grouped[category_id].append(hit["term"])

    parts = []
    for category_id in order:
        label = _label(category_id)
        terms = ", ".join(grouped[category_id])
        parts.append(f"{label} ({terms})")
    return "; ".join(parts)


def _label(category_id: str) -> str:
    if category_id == "cross_contact":
        return "Cross-contact"
    return TRIGGERS[category_id]["label"]
