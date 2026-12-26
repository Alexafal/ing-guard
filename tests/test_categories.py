"""Tests for multi-category scanning (Step B)."""

import pytest

from allium_scanner import Verdict, scan


def test_peanut_plural_matches():
    result = scan("peanuts", categories=("peanut",))
    assert result.verdict is Verdict.RISKY
    assert any(match.term == "peanut" for match in result.matches)


def test_nut_does_not_match_nutmeg_or_butternut():
    for text in ("nutmeg", "butternut"):
        result = scan(text, categories=("tree_nut",))
        assert result.verdict is Verdict.LIKELY_SAFE, text
        assert result.matches == (), text


def test_dairy_exclusions_do_not_trigger():
    for text in (
        "coconut milk",
        "almond milk",
        "oat milk",
        "soy milk",
        "cocoa butter",
        "shea butter",
        "peanut butter",
    ):
        result = scan(text, categories=("dairy",))
        assert result.verdict is Verdict.LIKELY_SAFE, text
        assert result.matches == (), text


def test_pesto_flags_in_all_three_categories():
    result = scan(
        "Pesto Pasta",
        categories=("allium", "tree_nut", "dairy"),
    )
    for category in ("allium", "tree_nut", "dairy"):
        matches = result.category_results[category].matches
        assert any(match.term == "pesto" for match in matches), category


def test_dairy_free_does_not_negate_garlic():
    result = scan(
        "dairy-free garlic bread",
        categories=("allium", "dairy"),
    )
    assert result.verdict is Verdict.RISKY

    dairy_matches = result.category_results["dairy"].matches
    assert dairy_matches
    assert all(match.negated for match in dairy_matches)

    garlic_matches = [
        match for match in result.matches
        if match.term == "garlic" and match.category == "allium"
    ]
    assert len(garlic_matches) == 1
    assert garlic_matches[0].negated is False


def test_cross_contact_phrase_is_context_for_allergen():
    result = scan(
        "French Fries - shared fryer",
        categories=("dairy",),
    )
    assert result.verdict is Verdict.CHECK
    assert any(
        match.reason == "cross-contact warning: ask the kitchen"
        for match in result.matches
    )
    assert any(match.tier.value == "CONTEXT" for match in result.matches)


def test_unknown_category_raises():
    with pytest.raises(ValueError):
        scan("rice", categories=("not_a_category",))


def test_empty_category_selection_raises():
    with pytest.raises(ValueError):
        scan("rice", categories=())
