"""Mustard trigger data."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    key: str
    label: str
    kind: str
    direct: tuple[str, ...]
    hidden: dict[str, str]
    context: dict[str, str]
    exclusions: tuple[str, ...] = ()
    languages: tuple[str, ...] = ("en",)


DIRECT = (
    "mustard",
    "mustard seed",
    "mustard seeds",
    "mustard oil",
    "mustard powder",
    "dijon",
    # French / Spanish / Italian / German (TODO(review))
    "moutarde", "graine de moutarde",
    "mostaza", "semilla de mostaza",
    "senape", "semi di senape",
    "senf", "senfkorn",
    # Vietnamese (TODO(review))
    "hat cai", "dau cai",
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "芥末", "黄芥末", "芥末酱", "芥末籽", "芥菜", "芥籽",
    "マスタード", "からし", "カラシ", "辛子", "洋からし", "粒マスタード",
    "和からし", "練りからし",
    "겨자", "겨자소스", "겨자기름", "겨자씨", "연겨자", "황겨자",
    "มัสตาร์ด", "เมล็ดมัสตาร์ด", "น้ำมันมัสตาร์ด", "ผงมัสตาร์ด",
    "มัสตาร์ดเหลือง",
)

HIDDEN = {
    "honey mustard": "mustard-based sauce",
    "mustard sauce": "mustard-based sauce",
    "vinaigrette": "often contains mustard",
    "mayonnaise": "often contains mustard",
    "marinade": "often contains mustard",
    "bbq sauce": "often contains mustard",
    "barbecue": "sauces often contain mustard",
    "worcestershire": "can contain mustard",
    "caesar": "dressing can contain mustard",
    "curry": "often contains mustard seed",
    "pickle": "often contains mustard seed",
    "relish": "often contains mustard",
    "chutney": "often contains mustard",
    "rub": "dry rubs often contain mustard",
    "seasoning": "blends often contain mustard",
    "wasabi": "related mustard-family ingredient",
    "horseradish": "related mustard-family ingredient",
}

CONTEXT = {
    "may contain": "cross-contact warning: ask the kitchen",
    "may contain traces": "cross-contact warning: ask the kitchen",
    "contains traces": "cross-contact warning: ask the kitchen",
    "processed in a facility": "cross-contact warning: ask the kitchen",
    "produced in a facility": "cross-contact warning: ask the kitchen",
    "shared equipment": "cross-contact warning: ask the kitchen",
    "shared fryer": "cross-contact warning: ask the kitchen",
    "shared frying oil": "cross-contact warning: ask the kitchen",
    "manufactured in a facility": "cross-contact warning: ask the kitchen",
    "made in a facility": "cross-contact warning: ask the kitchen",
    "cross contact": "cross-contact warning: ask the kitchen",
    "cross-contact": "cross-contact warning: ask the kitchen",
}

EXCLUSIONS = ()

CATEGORY = Category(
    key="mustard",
    label="Mustard",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
