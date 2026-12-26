"""Command-line menu scanner for hidden allium ingredients.

Usage:
    python cli.py "Dish name"
    python cli.py "Dish name" --description "ingredients or menu text"
"""

from __future__ import annotations

import argparse
import sys

from allium_scanner import ScanResult, scan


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


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan a dish name and description for hidden allium ingredients."
    )
    parser.add_argument("dish", help="The dish name, for example \"Pesto Pasta\".")
    parser.add_argument(
        "-d",
        "--description",
        default="",
        help="Ingredients or menu text, for example \"basil, pine nuts, parmesan\".",
    )
    args = parser.parse_args(argv)

    try:
        result = scan(args.dish, args.description)
    except (TypeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    _print_result(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
