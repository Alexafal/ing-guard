"""Shellfish trigger data."""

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
    "shellfish",
    "seafood",
    "shrimp",
    "prawn",
    "crab",
    "lobster",
    "clam",
    "mussel",
    "oyster",
    "scallop",
    "squid",
    "calamari",
    "octopus",
    "crawfish",
    "crayfish",
    "langoustine",
    "abalone",
    "conch",
    "udang",
    "kerang",
    "cumi",
    "gurita",
    "kepiting",
    "remis",
    "tiram",
    "shrimp paste",
    "prawn paste",
    "terasi",
    "belacan",
    "krill",
    # French / Spanish / Italian / German (TODO(review))
    "crevette", "crabe", "homard", "moule", "huitre", "coquille",
    "poulpe",
    "gamba", "camaron", "cangrejo", "langosta", "mejillon", "ostra",
    "pulpo",
    "gambero", "granchio", "aragosta", "cozza", "ostrica", "capasanta",
    "polpo",
    "garnele", "krabbe", "hummer", "muschel", "auster", "kalmar",
    "oktopus",
    # Vietnamese (TODO(review))
    "tom", "cua", "muc", "so",
    # TODO(review): confidence for Indonesian terms.
)

HIDDEN = {
    "oyster sauce": "shellfish-based sauce",
    "bisque": "shellfish soup",
    "chowder": "often shellfish",
    "paella": "often contains shellfish",
    "gumbo": "often contains shellfish",
    "jambalaya": "often contains shellfish",
    "tom yum": "often contains shrimp",
    "laksa": "often contains shrimp",
    "sambal terasi": "shrimp paste sambal",
    "surimi": "processed seafood",
    "imitation crab": "processed seafood",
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
    key="shellfish",
    label="Shellfish",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'vi'),
)
