"""Egg trigger data."""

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
    "egg",
    "eggs",
    "albumin",
    "albumen",
    "lysozyme",
    "ovomucoid",
    "mayonnaise",
    "mayo",
    "meringue",
    "eggnog",
    "hollandaise",
    "bearnaise",
    "aioli",
    # TODO(review): confidence for Indonesian terms.
    "telur",
    "telur dadar",
    # French / Spanish / Italian / German (TODO(review))
    "oeuf", "oeufs", "jaune d'oeuf", "blanc d'oeuf",
    "huevo", "huevos", "clara de huevo", "yema",
    "uovo", "uova", "tuorlo",
    "ei", "eier", "eigelb", "eiweiss",
    # Vietnamese (TODO(review))
    "trung", "long do", "long trang",
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "蛋", "鸡蛋", "鸭蛋", "咸蛋", "皮蛋", "蛋黄", "蛋清", "蛋液",
    "卵", "たまご", "玉子", "卵黄", "卵白", "全卵", "ゆで卵", "生卵",
    "温泉卵",
    "계란", "달걀", "노른자", "흰자", "난황", "난백",
    "ไข่", "ไข่ไก่", "ไข่แดง", "ไข่ขาว", "ไข่เป็ด", "ไข่ต้ม", "ไข่เจียว",
    "ไข่ทอด", "ไข่ลวก",
)

HIDDEN = {
    "carbonara": "egg and cheese sauce",
    "frittata": "egg dish",
    "quiche": "egg and cream filling",
    "omelette": "egg dish",
    "omelet": "egg dish",
    "scrambled": "often egg",
    "egg wash": "egg coating",
    "batter": "often contains egg",
    "breaded": "breading often uses egg",
    "tempura": "batter often contains egg",
    "cake": "often contains egg",
    "cookie": "often contains egg",
    "muffin": "often contains egg",
    "pancake": "often contains egg",
    "waffle": "often contains egg",
    "french toast": "egg-soaked bread",
    "custard": "egg and milk base",
    "pudding": "often egg-based",
    "noodle": "egg noodles are common",
    "pasta": "fresh pasta often contains egg",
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

# "eggplant" looks like an egg word but is a vegetable.
EXCLUSIONS = (
    "eggplant",
    "egg plant",
    "egg cream",  # contains no egg
    # Tapioca pearls (bubble tea) are called "ไข่มุก" in Thai.
    "ไข่มุก",
)

CATEGORY = Category(
    key="egg",
    label="Egg",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
