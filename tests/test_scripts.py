"""Script-aware normalization and matching tests."""

from allium_scanner import scan
from allium_scanner.checker import _normalize


def test_kana_is_not_accent_stripped():
    assert _normalize("にんにく") == "にんにく"


def test_full_width_latin_matches():
    result = scan("ＧＡＲＬＩＣ")
    assert result.verdict.value == "RISKY"


def test_onion_soup_gives_one_onion_match():
    result = scan("洋葱汤")
    assert [match.term for match in result.matches] == ["洋葱"]


def test_thai_string_with_no_spaces_matches():
    result = scan("กระเทียม")
    assert result.verdict.value == "RISKY"


def test_offsets_slice_original_text():
    result = scan("x大蒜y")
    match = result.matches[0]
    assert result.text[match.start:match.end] == "大蒜"


def test_turkish_i_does_not_crash_or_false_match():
    result = scan("I İ ı sarimsak")
    assert result.verdict.value == "LIKELY_SAFE"
    assert result.coverage == "full"
