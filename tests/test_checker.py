"""Tests for the allium scanner.

Run from the ing_guard folder:

    .venv/bin/python -m pytest
"""

import pytest

from allium_scanner import Tier, Verdict, scan


def test_does_not_match_inside_words():
    # "archive" contains "chive", but it is not the word "chive".
    result = scan("archive")
    assert result.verdict is Verdict.LIKELY_SAFE
    assert result.matches == ()

    # "leeks" is the plural of "leek", so it must match.
    result = scan("leeks")
    assert result.verdict is Verdict.RISKY


def test_ignores_case_accents_and_punctuation():
    for text in ("Ail", "GARLIC", "garlic,", "Échalote"):
        result = scan(text)
        assert result.verdict is Verdict.RISKY, text
        assert result.matches[0].tier is Tier.DIRECT, text


def test_overlap_and_hyphen_rules():
    # "spring onion" must give one match: "onion".
    result = scan("spring onion")
    assert result.verdict is Verdict.RISKY
    assert [match.term for match in result.matches] == ["onion"]

    # A hyphen and a space must give the same result.
    for text in ("stir fry", "stir-fry"):
        result = scan(text)
        assert result.verdict is Verdict.CHECK, text
        assert [match.term for match in result.matches] == ["stir-fry"], text


def test_negation_before_and_after():
    # "free" right after the trigger negates it.
    result = scan("garlic-free")
    assert result.verdict is Verdict.CHECK
    assert all(match.negated for match in result.matches)

    # A negation word before the trigger negates it.
    result = scan("no onion")
    assert result.verdict is Verdict.CHECK
    assert all(match.negated for match in result.matches)

    # Indonesian negation.
    result = scan("tanpa bawang")
    assert result.verdict is Verdict.CHECK
    assert all(match.negated for match in result.matches)

    # "free" belongs to "gluten", not to "garlic".
    result = scan("gluten-free garlic bread")
    assert result.verdict is Verdict.RISKY
    garlic = [match for match in result.matches if match.term == "garlic"]
    assert len(garlic) == 1
    assert garlic[0].negated is False


def test_negation_does_not_cross_a_comma():
    result = scan("no onion, garlic butter")
    assert result.verdict is Verdict.RISKY

    by_term = {match.term: match for match in result.matches}
    assert by_term["onion"].negated is True
    assert by_term["garlic"].negated is False


def test_sample_ingredient_label_is_risky():
    result = scan("Rice, carrots, peas, corn, garlic and soy sauce")
    assert result.verdict is Verdict.RISKY
    assert any(
        match.term == "garlic" and match.tier is Tier.DIRECT and not match.negated
        for match in result.matches
    )


def test_context_tier_gives_check():
    result = scan("Vegetable Fried Rice")
    assert result.verdict is Verdict.CHECK
    assert [match.term for match in result.matches] == ["fried rice"]
    assert result.matches[0].tier is Tier.CONTEXT


def test_indonesian_dishes():
    # Hidden template dish: bumbu base -> CHECK.
    result = scan("Nasi Goreng Kampung")
    assert result.verdict is Verdict.CHECK
    assert any(match.tier is Tier.HIDDEN for match in result.matches)

    # Direct ingredient in the name -> RISKY.
    result = scan("Bawang Goreng")
    assert result.verdict is Verdict.RISKY
    assert result.matches[0].term == "bawang"


def test_clean_dishes_are_likely_safe():
    for text in ("Steamed Rice", "plain white rice"):
        result = scan(text)
        assert result.verdict is Verdict.LIKELY_SAFE, text
        assert result.matches == (), text


def test_bad_input_raises_clear_errors():
    with pytest.raises(TypeError):
        scan(None)

    with pytest.raises(ValueError):
        scan("")

    with pytest.raises(ValueError):
        scan("   ")

    with pytest.raises(ValueError):
        scan("a" * 10000)
