"""Trigger registry. One CATEGORY object per category."""

from .allium import CATEGORY as ALLIUM_CATEGORY

REGISTRY = {ALLIUM_CATEGORY.key: ALLIUM_CATEGORY}

__all__ = ["REGISTRY"]
