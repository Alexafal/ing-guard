"""Gluten and wheat trigger data."""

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
    "gluten",
    "wheat",
    "flour",
    "semolina",
    "durum",
    "spelt",
    "kamut",
    "triticale",
    "farro",
    "bulgur",
    "couscous",
    "seitan",
    "barley",
    "rye",
    "malt",
    "terigu",
    "tepung terigu",
    # French / Spanish / Italian / German (TODO(review))
    "ble", "farine", "semoule", "orge", "seigle",
    "trigo", "harina", "cebada", "centeno",
    "frumento", "farina", "orzo", "segale",
    "weizen", "mehl", "gerste", "roggen",
    # Vietnamese (TODO(review))
    "bot mi", "luoc mach", "lua mach",
    # TODO(review): confidence for Indonesian terms.
)

HIDDEN = {
    "bread": "wheat flour",
    "pasta": "wheat pasta is common",
    "noodle": "wheat noodles are common",
    "mie": "wheat noodles are common",
    "roti": "wheat flatbread",
    "pangsit": "wheat wrapper",
    "dumpling": "wheat wrapper",
    "wonton": "wheat wrapper",
    "gyoza": "wheat wrapper",
    "soy sauce": "usually contains wheat",
    "kecap": "often contains wheat",
    "kecap manis": "often contains wheat",
    "teriyaki": "often contains wheat",
    "hoisin": "often contains wheat",
    "oyster sauce": "often contains wheat",
    "gravy": "often thickened with flour",
    "roux": "flour and fat",
    "bechamel": "flour-thickened sauce",
    "battered": "batter often contains flour",
    "breaded": "breading often contains flour",
    "tempura": "batter contains flour",
    "cake": "wheat flour",
    "cookie": "wheat flour",
    "pastry": "wheat flour",
    "pie crust": "wheat flour",
    "pizza": "wheat crust",
    "burger bun": "wheat bun",
    "wrap": "wheat tortilla",
    "tortilla": "often wheat",
    "flatbread": "wheat flour",
    "pita": "wheat flour",
    "naan": "wheat flour",
    "crouton": "wheat bread",
    "breadcrumb": "wheat bread",
    "breadcrumbs": "wheat bread",
    "stuffing": "bread-based",
    "beer": "barley-based",
    "cereal": "often contains wheat or barley",
    "oats": "often cross-contact with gluten",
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

# Buckwheat is not wheat.
EXCLUSIONS = (
    "buckwheat",
    "buckwheat flour",
    "buckwheat noodle",
    "buckwheat noodles",
)

CATEGORY = Category(
    key="gluten_wheat",
    label="Gluten / wheat",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'vi'),
)
