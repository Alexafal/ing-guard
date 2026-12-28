"""Language coverage tests."""

import pytest

from allium_scanner import Verdict, scan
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


# Step E: native terms for Chinese, Japanese, Korean, and Thai.
NATIVE_SAMPLES = [
    ("gluten_wheat", "小麦粉", "小麦粉", "밀가루", "แป้งสาลี"),
    ("dairy", "牛奶", "牛乳", "우유", "นมสด"),
    ("egg", "鸡蛋", "卵", "계란", "ไข่"),
    ("peanut", "花生", "ピーナッツ", "땅콩", "ถั่วลิสง"),
    ("tree_nut", "杏仁", "アーモンド", "아몬드", "อัลมอนด์"),
    ("soy", "豆腐", "豆腐", "두부", "เต้าหู้"),
    ("sesame", "芝麻", "ごま", "참깨", "เมล็ดงา"),
    ("fish", "三文鱼", "サーモン", "연어", "น้ำปลา"),
    ("shellfish", "虾", "エビ", "새우", "กุ้ง"),
    ("mustard", "芥末", "マスタード", "겨자", "มัสตาร์ด"),
]


@pytest.mark.parametrize("category,zh,ja,ko,th", NATIVE_SAMPLES)
def test_native_terms_raise_risky_in_each_language(category, zh, ja, ko, th):
    for text in (zh, ja, ko, th):
        result = scan(text, categories=(category,))
        assert result.verdict is Verdict.RISKY, (category, text)
        assert result.coverage == "full", (category, text)
        assert result.category_results[category].matches, (category, text)


def test_native_exclusions_do_not_trigger():
    cases = [
        ("gluten_wheat", "荞麦面"),
        ("gluten_wheat", "そば"),
        ("gluten_wheat", "메밀"),
        ("dairy", "椰奶"),
        ("dairy", "豆乳"),
        ("dairy", "ピーナッツバター"),
        ("dairy", "땅콩버터"),
        ("dairy", "นมถั่วเหลือง"),
        ("dairy", "เนยถั่ว"),
        ("dairy", "ขนม"),
        ("egg", "ไข่มุก"),
        ("tree_nut", "肉豆蔻"),
        ("tree_nut", "ナツメグ"),
        ("tree_nut", "육두구"),
        ("shellfish", "蟹味菇"),
        ("sesame", "들깨"),
    ]
    for category, text in cases:
        result = scan(text, categories=(category,))
        assert result.matches == (), (category, text)
        assert result.verdict is Verdict.LIKELY_SAFE, (category, text)


def test_thai_dairy_term_after_snack_word_is_found():
    result = scan("ขนมนมสด", categories=("dairy",))
    assert result.verdict is Verdict.RISKY


def test_thai_generic_nut_word_is_check_not_risky():
    result = scan("ถั่ว", categories=("peanut",))
    assert result.verdict is Verdict.CHECK
