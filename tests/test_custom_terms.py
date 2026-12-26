"""Custom flag term tests (Slice 8 Step B)."""

import pytest

from allium_scanner import scan


def test_custom_term_marks_dish_risky():
    result = scan("Plain Rice", custom_terms=["coriander"])
    assert result.verdict.value == "LIKELY_SAFE"

    result = scan("Coriander Rice", custom_terms=["coriander"])
    assert result.verdict.value == "RISKY"
    assert result.category_results["custom"].verdict.value == "RISKY"
    assert [m.term for m in result.matches] == ["coriander"]


def test_custom_terms_are_additive_never_suppressing():
    result = scan("Garlic Bread", custom_terms=["coriander"])
    assert result.verdict.value == "RISKY"
    assert any(m.category == "allium" for m in result.matches)


def test_regex_metacharacters_are_escaped():
    result = scan("I love c++ and (garlic here", custom_terms=["c++", "(garlic"])
    assert result.verdict.value == "RISKY"
    terms = [m.term for m in result.matches if m.category == "custom"]
    assert "c++" in terms
    assert "(garlic" in terms
    # The unescaped built-in "garlic" is also found separately.
    assert any(m.category == "allium" for m in result.matches)


def test_plain_word_does_not_match_inside_word():
    result = scan("MSG-free rice", custom_terms=["MSG"])
    assert result.verdict.value == "CHECK"  # negated claim, not proof


def test_custom_terms_max_30():
    terms = [f"term{i}" for i in range(30)]
    assert scan("plain rice", custom_terms=terms).verdict.value == "LIKELY_SAFE"
    with pytest.raises(ValueError):
        scan("plain rice", custom_terms=terms + ["one-more"])


def test_custom_term_too_long():
    with pytest.raises(ValueError):
        scan("plain rice", custom_terms=["x" * 41])


def test_custom_term_empty_rejected():
    with pytest.raises(ValueError):
        scan("plain rice", custom_terms=["  "])


def test_custom_term_control_chars_rejected():
    with pytest.raises(ValueError):
        scan("plain rice", custom_terms=["a\x00b"])


def test_unspaced_script_custom_term_matches():
    result = scan("coriander香菜", custom_terms=["香菜"])
    assert result.verdict.value == "RISKY"
    assert [m.term for m in result.matches] == ["香菜"]


def test_custom_terms_case_and_accent_insensitive():
    result = scan("CREME brulee", custom_terms=["crème"])
    assert result.verdict.value == "RISKY"
