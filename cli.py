"""Command-line menu scanner for hidden allium ingredients.

Usage:
    python cli.py "Dish name"
    python cli.py "Dish name" --description "ingredients or menu text"
    python cli.py --image menu.jpg
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from allium_scanner import ScanResult, scan
from allium_scanner.menu import parse_menu_text, scan_menu

OCR_WARNING = (
    "Text was read from a photo. Compare it with the menu before trusting "
    "any result."
)


def _print_result(result: ScanResult) -> None:
    print(f"Dish: {result.text}")
    print(f"Verdict: {result.verdict.value}")
    print(f"Message: {result.message}")

    if not result.matches:
        return

    print("Matches:")
    for match in result.matches:
        status = "negated" if match.negated else "active"
        print(f"  - {match.term} [{match.tier.value}] ({match.reason}) - {status}")


def _run_image(path: str) -> int:
    try:
        from allium_scanner import OcrError, extract_text
    except Exception as error:  # pragma: no cover - optional dependency missing
        print(f"Error: OCR is not available: {error}", file=sys.stderr)
        return 2

    image_path = Path(path)
    try:
        image_bytes = image_path.read_bytes()
    except OSError as error:
        print(f"Error: could not read image file: {error}", file=sys.stderr)
        return 2

    try:
        ocr_result = extract_text(image_bytes)
    except Exception as error:  # OcrError and friends are ValueErrors
        print(f"Error: {error}", file=sys.stderr)
        return 2

    print(f"OCR mean confidence: {ocr_result.mean_confidence:.1f}")
    for warning in ocr_result.warnings:
        print(f"Warning: {warning}")
    print(OCR_WARNING)

    items = parse_menu_text(ocr_result.text)
    if not items:
        print("No menu items found in the OCR text.")
        return 0

    results = scan_menu(items, source="ocr")
    for item_result in results:
        _print_result(item_result.scan_result)
        print()
    return 0


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan a dish name and description for hidden allium ingredients."
    )
    parser.add_argument(
        "dish",
        nargs="?",
        default="",
        help="The dish name, for example \"Pesto Pasta\".",
    )
    parser.add_argument(
        "-d",
        "--description",
        default="",
        help="Ingredients or menu text, for example \"basil, pine nuts, parmesan\".",
    )
    parser.add_argument(
        "--image",
        help="Path to a photo of a menu. Runs OCR, then scans every item.",
    )
    args = parser.parse_args(argv)

    if args.image:
        return _run_image(args.image)

    if not args.dish.strip() and not args.description.strip():
        parser.error("give a dish name, or use --image PATH")

    try:
        result = scan(args.dish, args.description)
    except (TypeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    _print_result(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
