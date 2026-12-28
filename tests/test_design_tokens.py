"""Contrast and token checks for web/static/style.css (Slice 10 Step B).

The design brief requires every text/background pair in light and dark
mode to reach 4.5:1, and control edges and focus rings to reach 3:1.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "web" / "static" / "style.css").read_text(encoding="utf-8")


def _luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]

    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(fg: str, bg: str) -> float:
    lighter = max(_luminance(fg), _luminance(bg))
    darker = min(_luminance(fg), _luminance(bg))
    return (lighter + 0.05) / (darker + 0.05)


def _tokens(block: str) -> dict:
    return dict(re.findall(r"(--[\w-]+):\s*([^;]+);", block))


_root_blocks = re.findall(r":root\s*\{([^}]*)\}", CSS)
assert len(_root_blocks) >= 2, "expected light and dark :root token blocks"
LIGHT = _tokens(_root_blocks[0])
DARK = {**LIGHT, **_tokens(_root_blocks[1])}

TEXT_PAIRS = [
    ("--color-text", "--color-bg"),
    ("--color-text", "--color-surface"),
    ("--color-text-muted", "--color-bg"),
    ("--color-text-muted", "--color-surface"),
    ("--color-risky-text", "--color-surface"),
    ("--color-risky-text", "--color-risky-bg"),
    ("--color-check-text", "--color-surface"),
    ("--color-check-text", "--color-check-bg"),
    ("--color-safe-text", "--color-surface"),
    ("--color-safe-text", "--color-safe-bg"),
    ("--color-primary-text", "--color-primary"),
    ("--color-primary-text", "--color-primary-hover"),
    ("--color-danger-text", "--color-danger"),
    ("--color-danger-text", "--color-danger-hover"),
    ("--color-highlight-text", "--color-highlight-bg"),
]

CONTROL_PAIRS = [
    ("--color-border-control", "--color-surface"),
    ("--color-border-control", "--color-bg"),
    ("--focus-color", "--color-bg"),
    ("--focus-color", "--color-surface"),
]


def _check(pairs, minimum, mode):
    failures = []
    for fg, bg in pairs:
        ratio = _contrast(mode[fg], mode[bg])
        if ratio < minimum:
            failures.append(f"{fg} on {bg}: {ratio:.2f}:1")
    return failures


def test_light_text_pairs_meet_aa():
    assert _check(TEXT_PAIRS, 4.5, LIGHT) == []


def test_dark_text_pairs_meet_aa():
    assert _check(TEXT_PAIRS, 4.5, DARK) == []


def test_control_edges_and_focus_rings_meet_three_to_one():
    assert _check(CONTROL_PAIRS, 3.0, LIGHT) == []
    assert _check(CONTROL_PAIRS, 3.0, DARK) == []


def test_dark_mode_and_reduced_motion_are_declared():
    assert "prefers-color-scheme: dark" in CSS
    assert "prefers-reduced-motion: reduce" in CSS


def test_reduced_motion_rule_disables_all_transitions_and_animations():
    block = CSS.split("@media (prefers-reduced-motion: reduce)", 1)[1]
    block = block.split("}", 1)[0] + "}"
    assert "transition: none !important;" in block
    assert "animation: none !important;" in block
    assert "scroll-behavior: auto !important;" in block
    assert "*," in block and "*::before," in block and "*::after" in block


def test_control_minimum_tap_target_is_44px():
    assert LIGHT["--control-min"] == "44px"
