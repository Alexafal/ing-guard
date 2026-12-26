"""Fish trigger data."""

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
    "fish",
    "ikan",
    "anchovy",
    "anchovies",
    "sardine",
    "sardines",
    "tuna",
    "salmon",
    "cod",
    "tilapia",
    "mackerel",
    "herring",
    "trout",
    "bass",
    "snapper",
    "grouper",
    "mahi",
    "halibut",
    "sole",
    "flounder",
    "catfish",
    "eel",
    "unagi",
    "bonito",
    "katsuo",
    "fish sauce",
    "nam pla",
    "patis",
    "nuoc mam",
    "terasi",
    "belacan",
    "shrimp paste",
    # French / Spanish / Italian / German (TODO(review))
    "poisson", "anchois", "thon", "saumon", "morue", "truite",
    "pescado", "anchoa", "atun", "bacalao",
    "pesce", "acciuga", "tonno", "salmone", "merluzzo",
    "fisch", "sardelle", "thunfisch", "lachs", "kabeljau",
    # Vietnamese (TODO(review))
    "ca",
    # TODO(review): confidence for Indonesian terms.
)

HIDDEN = {
    "worcestershire": "commonly contains anchovy",
    "caesar": "dressing often contains anchovy",
    "dashi": "fish stock",
    "bonito flakes": "dried fish",
    "katsuobushi": "dried fish",
    "fish stock": "fish-based stock",
    "fish broth": "fish-based broth",
    "fish paste": "fish-based paste",
    "surimi": "processed fish",
    "imitation crab": "processed fish",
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
    key="fish",
    label="Fish",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'vi'),
)
