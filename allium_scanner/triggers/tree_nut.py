"""Tree nut trigger data."""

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
    "tree nut",
    "nut",
    "almond",
    "cashew",
    "walnut",
    "pecan",
    "pistachio",
    "hazelnut",
    "filbert",
    "brazil nut",
    "macadamia",
    "chestnut",
    "pine nut",
    "pignoli",
    # French / Spanish / Italian / German (TODO(review))
    "amande", "noisette", "noix", "cajou", "pistache", "marron",
    "almendra", "avellana", "nuez", "anacardo", "castana",
    "mandorla", "nocciola", "noce", "castagna",
    "mandel", "haselnuss", "walnuss", "pistazie", "kastanie",
    # Vietnamese (TODO(review))
    "hat", "dieu", "oc cho",
    # TODO(review): coconut is treated differently as a tree nut across
    # jurisdictions. It is left out of this list until you decide.
)

HIDDEN = {
    "praline": "nut-based confection",
    "marzipan": "almond paste",
    "nougat": "often contains nuts",
    "frangipane": "almond filling",
    "gianduja": "hazelnut chocolate",
    "amaretto": "almond liqueur",
    "nutella": "hazelnut spread",
    "pesto": "often contains pine nuts",
    "romesco": "often contains almonds or hazelnuts",
    "baklava": "nut-filled pastry",
    "trail mix": "often contains nuts",
    "granola": "often contains nuts",
    "mixed nuts": "mixed tree nuts",
    "nut oil": "tree nut oil",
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

# "nutmeg" and "butternut" look like nuts but are not tree nuts.
EXCLUSIONS = (
    "nutmeg",
    "butternut",
    "butternut squash",
)

CATEGORY = Category(
    key="tree_nut",
    label="Tree nut",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'fr', 'es', 'it', 'de', 'vi'),
)
