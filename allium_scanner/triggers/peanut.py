"""Peanut trigger data."""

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
    "peanut",
    "groundnut",
    "arachis",
    "monkey nut",
    # TODO(review): confidence for Indonesian terms.
    "kacang tanah",
    # French / Spanish / Italian / German (TODO(review))
    "arachide", "cacahuete", "cacahuate", "mani", "erdnuss", "erdnusse",
    "nocciolina", "noccioline",
    # Vietnamese (TODO(review))
    "dau phong", "lac",
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "花生", "落花生", "花生酱", "花生油",
    "ピーナッツ", "ピーナツ", "ピーナッツバター", "ピーナツバター",
    "ピーナッツオイル",
    "땅콩", "땅콩버터", "땅콩기름",
    "ถั่วลิสง", "น้ำมันถั่วลิสง", "เนยถั่ว", "ซอสถั่ว",
)

HIDDEN = {
    "satay": "satay is usually served with peanut sauce",
    "satay sauce": "peanut sauce",
    "peanut sauce": "peanut-based sauce",
    "sambal kacang": "peanut sambal",
    "bumbu kacang": "peanut sauce base",
    "gado-gado": "served with peanut sauce",
    "pecel": "peanut sauce",
    "karedok": "peanut sauce",
    "kung pao": "often contains peanuts",
    "mole": "often contains peanuts",
    "trail mix": "often contains peanuts",
    "granola": "often contains peanuts",
    "mixed nuts": "may include peanuts",
    "kacang": "often peanut in Indonesian cooking",
    # TODO(review): "kacang" can mean other nuts or beans.
    # Thai word for nut or bean; can mean peanut (TODO(review))
    "ถั่ว": "Thai word for nut or bean; can mean peanut",
    "สะเต๊ะ": "satay is usually served with peanut sauce",
}

CONTEXT = {
    # Cross-contact phrases are a context signal for every allergen category.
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

# Peanut has no common false-positive phrases in this batch.
EXCLUSIONS = ()

CATEGORY = Category(
    key="peanut",
    label="Peanut",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
