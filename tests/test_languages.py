"""Language coverage tests."""

from allium_scanner import scan
from allium_scanner.languages import LANGUAGES


def test_all_category_languages_are_declared():
    from allium_scanner.triggers import REGISTRY

    for category in REGISTRY.values():
        for code in category.languages:
            assert code in LANGUAGES


def test_cyrillic_input_is_never_likely_safe():
    result = scan("чеснок")
    assert result.verdict.value == "CHECK"
    assert result.coverage == "partial"
    assert "Language not covered" in result.coverage_warning


def test_mixed_covered_input_is_fully_covered():
    result = scan("Nasi goreng ayam")
    assert result.coverage == "full"


def test_mostly_unknown_script_input_is_partial():
    result = scan("чеснок garlic")
    # Majority Cyrillic, so coverage is partial even though one word is Latin.
    assert result.coverage == "partial"


def test_covered_language_with_no_match_stays_honest():
    result = scan("plain rice")
    assert result.verdict.value == "LIKELY_SAFE"
    assert "in the languages we cover" in result.message or result.message.startswith("No known triggers")
    assert result.coverage == "full"
