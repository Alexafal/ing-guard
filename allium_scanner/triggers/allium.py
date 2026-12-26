"""Allium trigger data.

This is the only category in Step A. The data is moved unchanged from the
old flat triggers module.
"""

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


# Tier 1: the ingredient itself is an allium -> RISKY
DIRECT = (
    # English
    "garlic", "garlick", "onion", "onoin", "shallot", "shalot",
    "scallion", "scallin", "chive", "leek", "ramps", "ramp",
    "ramson", "ramsons", "allium", "alium",
    # OCR-friendly variants for Indonesian "bawang"
    "bawang", "bawing", "bawng",
    # French / Spanish / Italian / German
    "ail", "echalote", "oignon", "ciboulette", "poireau",
    "ajo", "cebolla", "cebollino", "puerro",
    "aglio", "cipolla", "porro",
    "knoblauch", "zwiebel", "schnittlauch", "lauch",
    # Indonesian / Malay ("bawang" covers putih, merah, bombay, goreng, daun)
    "kucai", "kuchai",
    # Japanese / Chinese / Thai / Hindi (romanized)
    "negi", "tamanegi", "ninniku", "nira", "jiucai", "kratiem",
    "lehsun", "pyaz",
    # Native scripts (Step B samples)
    "大蒜", "洋葱", "葱", "韭菜", "にんにく", "กระเทียม",
    # Korean
    "마늘", "양파", "파", "부추", "대파",
    # Vietnamese
    "tỏi", "hành", "hẹ", "hành tây", "hành lá",
)

# Tier 2: often or usually contains allium -> CHECK
HIDDEN = {
    # Sauces, dips, condiments
    "aioli": "garlic emulsion",
    "toum": "garlic sauce",
    "pesto": "usually raw garlic",
    "chimichurri": "garlic-heavy herb sauce",
    "salsa": "usually onion and/or garlic",
    "pico de gallo": "raw onion",
    "guacamole": "often raw onion",
    "tzatziki": "usually garlic",
    "hummus": "usually garlic",
    "baba ganoush": "often garlic",
    "ranch": "garlic and onion powder",
    "caesar": "dressing often contains garlic",
    "worcestershire": "commonly contains garlic and onion",
    "bbq sauce": "onion/garlic powder common",
    "barbecue": "sauces and rubs often contain onion/garlic",
    "ketchup": "some brands use onion powder",
    "sriracha": "contains garlic",
    "sambal": "usually shallot/garlic",
    "sambel": "usually shallot/garlic",
    "terasi": "shrimp paste, often blended with shallot/garlic in sambal",
    "belacan": "shrimp paste, often blended with shallot/garlic in sambal",
    "shrimp paste": "often mixed with shallot/garlic in pastes",
    "chili crisp": "usually fried shallot/garlic",
    "xo sauce": "shallot and garlic",
    "hoisin": "commonly contains garlic",
    "teriyaki": "often contains garlic",
    "harissa": "usually garlic",
    "adobo": "garlic-based seasoning/marinade",
    "kimchi": "garlic and scallion",
    "gochujang": "some versions contain garlic/onion",
    # Bases and stocks
    "mirepoix": "onion base",
    "sofrito": "onion/garlic base",
    "soffritto": "onion base",
    "battuto": "onion base",
    "holy trinity": "onion base",
    "stock": "usually simmered with onion",
    "broth": "usually simmered with onion",
    "bouillon": "usually contains onion/garlic",
    "kaldu": "Indonesian stock, often contains bawang",
    "consomme": "usually simmered with onion",
    "gravy": "often onion-based",
    # Seasonings that can hide allium
    "seasoning": "blends often include onion/garlic powder",
    "spice blend": "often includes onion/garlic powder",
    "spice mix": "often includes onion/garlic powder",
    "spice": "unspecified spices can include allium",
    "natural flavor": "unspecified; can include allium",
    "natural flavour": "unspecified; can include allium",
    "rub": "dry rubs usually include garlic/onion powder",
    "masala": "usually onion/garlic base",
    "bumbu": "Indonesian spice paste, almost always bawang",
    "curry": "pastes and powders usually contain garlic/shallot",
    "tarka": "tempered onion/garlic",
    "tadka": "tempered onion/garlic",
    # Prepared dishes nearly always built on allium
    "marinara": "usually garlic and onion",
    "bolognese": "onion base",
    "ragu": "onion base",
    "nasi goreng": "fried rice made with bawang",
    "mie goreng": "fried noodles made with bawang",
    "soto": "Indonesian soup, bumbu base",
    "rawon": "bumbu base",
    "rendang": "bumbu base",
    "gulai": "bumbu base",
    "opor": "bumbu base",
    "balado": "chili paste with shallot/garlic",
    "satay sauce": "peanut sauce usually contains garlic/shallot",
    "peanut sauce": "usually contains garlic/shallot",
}

# Tier 3: dish type can't be judged from its name -> CHECK (weak signal)
CONTEXT = {
    "fried rice": "often seasoned with garlic/onion",
    "noodle": "often cooked in seasoned stock or sauce",
    "soup": "usually stock-based",
    "stew": "usually onion-based",
    "stir-fry": "often starts with garlic/onion",
    "sauce": "ingredients unknown",
    "dressing": "ingredients unknown",
    "marinade": "ingredients unknown",
    "marinated": "marinades often contain garlic/onion",
    "dumpling": "fillings often contain scallion/garlic",
    "meatball": "usually contains onion",
    "sausage": "usually contains onion/garlic",
    "burger": "patties are often seasoned with onion/garlic",
    "stuffing": "usually onion-based",
    "battered": "batter/seasoned flour can contain garlic/onion powder",
    "breaded": "breading can contain garlic/onion powder",
    "fried chicken": "seasoned flour or marinade",
}

CATEGORY = Category(
    key="allium",
    label="Onion & garlic",
    kind="allium",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=(),
    languages=("en", "id", "fr", "es", "it", "de", "zh", "ja", "ko", "th", "vi"),
)
"""Negation cues. Handled per occurrence by the checker (see NEGATION RULES).

Kept here for reference; the checker imports its own copies.
"""
NEGATION_BEFORE = ("no", "without", "sans", "sin", "tanpa", "bebas")
NEGATION_AFTER = ("free",)
