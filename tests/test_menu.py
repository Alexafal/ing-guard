"""Tests for batch menu scanning and parsing."""

from pathlib import Path

import pytest

from allium_scanner import MenuItem, Verdict, load_menu_csv, parse_menu_text, scan_menu


def test_parse_prices_and_separators():
    text = "Pesto Pasta - basil, pine nuts, parmesan Rp 25.000\n\nBawang Goreng: fried shallots 25k"
    items = parse_menu_text(text)
    assert len(items) == 2
    assert items[0].name == "Pesto Pasta"
    assert items[0].description == "basil, pine nuts, parmesan"
    assert items[1].name == "Bawang Goreng"
    assert items[1].description == "fried shallots"


def test_parse_blank_line_blocks():
    text = "Steamed Rice\nplain white rice\n\nTomato Soup\ntomato, cream\n$12.50"
    items = parse_menu_text(text)
    assert len(items) == 2
    assert items[0].name == "Steamed Rice"
    assert items[0].description == "plain white rice"
    assert items[1].name == "Tomato Soup"
    assert items[1].description == "tomato, cream"


def test_scan_menu_limit():
    items = [MenuItem(name="rice") for _ in range(201)]
    with pytest.raises(ValueError):
        scan_menu(items)


def test_one_bad_item_is_isolated():
    from allium_scanner import MenuItem

    items = [MenuItem(name=""), MenuItem(name="Bawang Goreng")]
    results = scan_menu(items)
    assert len(results) == 2
    assert results[0].scan_result.verdict is Verdict.CHECK
    assert "Could not scan" in results[0].scan_result.message
    assert results[1].scan_result.verdict is Verdict.RISKY


def test_sample_csv_loads_and_has_mixed_verdicts():
    path = Path(__file__).resolve().parent.parent / "data" / "sample_menu.csv"
    items = load_menu_csv(str(path))
    assert len(items) >= 12
    results = scan_menu(items)
    verdicts = {result.scan_result.verdict for result in results}
    assert Verdict.RISKY in verdicts
    assert Verdict.CHECK in verdicts
    assert Verdict.LIKELY_SAFE in verdicts
