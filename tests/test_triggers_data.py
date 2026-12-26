"""Data validation for trigger lists."""

import unicodedata

import pytest

from allium_scanner.triggers import REGISTRY


def _normalized_has_accent(term: str) -> bool:
    decomposed = unicodedata.normalize("NFKD", term)
    return any(unicodedata.combining(part) for part in decomposed)


def test_registry_is_not_empty():
    assert REGISTRY


@pytest.mark.parametrize("category_key", sorted(REGISTRY))
def test_category_data_is_clean(category_key):
    category = REGISTRY[category_key]
    assert category.key == category_key
    assert category.label
    assert category.kind in ("allium", "allergen")

    direct = list(category.direct)
    hidden = dict(category.hidden)
    context = dict(category.context)
    exclusions = list(category.exclusions)

    # All terms are lowercase strings. Latin-script terms must not carry
    # accents, because normalization strips them. Other scripts (for example
    # Vietnamese tone marks) may keep their marks.
    all_terms = direct + list(hidden) + list(context)
    for term in all_terms:
        assert isinstance(term, str) and term
        assert term == term.lower()
        if term.isascii():
            assert not _normalized_has_accent(term)

    # Exclusions are non-empty strings.
    for exclusion in exclusions:
        assert isinstance(exclusion, str) and exclusion
        assert exclusion == exclusion.lower()

    # No duplicate term inside one category.
    assert len(all_terms) == len(set(all_terms))

    # No term appears in two tiers of the same category.
    assert not (set(direct) & set(hidden))
    assert not (set(direct) & set(context))
    assert not (set(hidden) & set(context))

    # Every hidden and context term has a reason.
    for term, reason in hidden.items():
        assert isinstance(reason, str) and reason.strip()
    for term, reason in context.items():
        assert isinstance(reason, str) and reason.strip()
