"""Soy trigger data."""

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
    "soy",
    "soya",
    "soybean",
    "soybeans",
    "edamame",
    "tofu",
    "tahu",
    "tempe",
    "tempeh",
    "miso",
    "natto",
    "tamari",
    "soy sauce",
    "kecap",
    "kecap manis",
    "kecap asin",
    "tauco",
    "soy milk",
    "soy protein",
    "soy lecithin",
    "soybean oil",
    "hydrolyzed soy protein",
    "textured vegetable protein",
    "tvp",
    "kedelai",
    # French / Spanish / Italian / German (TODO(review))
    "sauce soja",
    "salsa de soja",
    "soia", "salsa di soia",
    "sojasauce",
    # Vietnamese (TODO(review))
    "dau nanh", "tuong",
    # TODO(review): confidence for Indonesian terms.
)

HIDDEN = {
    "teriyaki": "soy sauce base",
    "hoisin": "soy-based sauce",
    "worcestershire": "often contains soy",
    "margarine": "often soybean oil",
    "chocolate": "often soy lecithin",
    "mayonnaise": "often soybean oil",
    "salad dressing": "often soybean oil",
    "shortening": "often soybean oil",
    "vegetable oil": "often soybean oil",
    "protein bar": "often soy protein",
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
    key="soy",
    label="Soy",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'vi'),
)
