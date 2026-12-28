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
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "坚果", "杏仁", "腰果", "核桃", "榛子", "开心果", "碧根果",
    "夏威夷果", "板栗", "栗子", "松子", "巴旦木",
    "ナッツ", "アーモンド", "カシューナッツ", "クルミ", "ピスタチオ",
    "ヘーゼルナッツ", "マカダミア", "栗", "くり", "松の実",
    "ピーカンナッツ", "ブラジルナッツ",
    "견과", "견과류", "아몬드", "캐슈넛", "호두", "피스타치오",
    "헤이즐넛", "마카다미아", "잣", "밤", "피칸",
    "อัลมอนด์", "เม็ดมะม่วงหิมพานต์", "วอลนัท", "พิสตาชิโอ",
    "เฮเซลนัต", "แมคคาเดเมีย", "เกาลัด", "เมล็ดสน", "พีแคน",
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
    # Thai word for nut or bean; can mean tree nut (TODO(review))
    "ถั่ว": "Thai word for nut or bean; can mean tree nut",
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
    # Nutmeg and butternut in Chinese / Japanese / Korean / Thai (TODO(review))
    "肉豆蔻", "奶油南瓜",
    "ナツメグ", "バターナッツ",
    "육두구", "버터넛",
    "ลูกจันทน์เทศ", "บัตเตอร์นัต",
)

CATEGORY = Category(
    key="tree_nut",
    label="Tree nut",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
