"""Trigger registry. One CATEGORY object per category."""

from .allium import CATEGORY as ALLIUM_CATEGORY
from .dairy import CATEGORY as DAIRY_CATEGORY
from .peanut import CATEGORY as PEANUT_CATEGORY
from .tree_nut import CATEGORY as TREE_NUT_CATEGORY

REGISTRY = {
    ALLIUM_CATEGORY.key: ALLIUM_CATEGORY,
    DAIRY_CATEGORY.key: DAIRY_CATEGORY,
    PEANUT_CATEGORY.key: PEANUT_CATEGORY,
    TREE_NUT_CATEGORY.key: TREE_NUT_CATEGORY,
}

__all__ = ["REGISTRY"]
