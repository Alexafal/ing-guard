"""Dairy trigger data."""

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
    "dairy",
    "milk",
    "cheese",
    "butter",
    "cream",
    "yogurt",
    "yoghurt",
    "whey",
    "casein",
    "lactose",
    "ghee",
    "curd",
    "kefir",
    "paneer",
    "ricotta",
    "mozzarella",
    "parmesan",
    "cheddar",
    "brie",
    "camembert",
    "gouda",
    "feta",
    "halloumi",
    "queso",
    "creme",
    "crema",
    "buttermilk",
    "susu",
    "keju",
    # French / Spanish / Italian / German (TODO(review))
    "lait", "fromage", "beurre", "yaourt", "petit lait",
    "leche", "mantequilla", "nata", "yogur",
    "formaggio", "burro", "panna",
    "milch", "kase", "sahne", "joghurt",
    # Vietnamese (TODO(review))
    "sua", "pho mai", "bo", "kem", "sua chua",
    # TODO(review): confidence for Indonesian terms.
)

HIDDEN = {
    "pesto": "usually contains parmesan",
    "caesar": "dressing often contains parmesan",
    "alfredo": "cream and butter sauce",
    "carbonara": "cheese and cream",
    "bechamel": "milk and butter sauce",
    "mornay": "cheese sauce",
    "custard": "milk and egg base",
    "pudding": "often milk-based",
    "gelato": "milk-based",
    "chocolate": "often contains milk",
    "caramel": "often contains butter or cream",
    "ranch": "often contains buttermilk",
    "butter chicken": "butter and cream",
    "korma": "cream-based sauce",
    "tikka masala": "cream-based sauce",
    "chai": "milk tea",
    "latte": "milk coffee",
    "cappuccino": "milk coffee",
    "mocha": "milk and chocolate",
    "milkshake": "milk-based drink",
    "smoothie": "often milk or yogurt",
    "mashed potatoes": "often butter and milk",
    "mashed potato": "often butter and milk",
    "pancake": "often milk and butter",
    "waffle": "often milk and butter",
    "biscuit": "often butter or milk",
    "white sauce": "milk-based sauce",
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

# These look like dairy words but are not dairy.
EXCLUSIONS = (
    "coconut milk",  # coconut, not cow's milk
    "almond milk",  # nut-based drink
    "oat milk",  # grain-based drink
    "soy milk",  # soy-based drink
    "rice milk",  # grain-based drink
    "cocoa butter",  # fat from cocoa, not dairy butter
    "shea butter",  # fat from shea, not dairy butter
    "peanut butter",  # nut paste, not dairy butter
)

CATEGORY = Category(
    key="dairy",
    label="Dairy",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'vi'),
)
