"""Sesame trigger data."""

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
    "sesame",
    "sesame seed",
    "sesame seeds",
    "tahini",
    "halva",
    "halvah",
    "gingelly",
    "til",
    "wijen",
    "minyak wijen",
    "biji wijen",
    # French / Spanish / Italian / German (TODO(review))
    "huile de sesame",
    "aceite de sesamo",
    "tahina",
    "sesam", "sesamol", "sesampaste",
    # Vietnamese (TODO(review))
    "me", "dau me",
    # TODO(review): confidence for Indonesian terms.
)

HIDDEN = {
    "hummus": "tahini is sesame paste",
    "baba ganoush": "tahini is sesame paste",
    "falafel": "often contains sesame",
    "granola": "often contains sesame",
    "sushi": "often topped with sesame",
    "ramen": "often finished with sesame oil",
    "stir-fry": "often uses sesame oil",
    "marinade": "often uses sesame oil",
    "dressing": "often uses sesame oil",
    "sauce": "often uses sesame oil",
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
    key="sesame",
    label="Sesame",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'vi'),
)
