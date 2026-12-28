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
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "虾", "虾仁", "虾皮", "虾酱", "蟹", "螃蟹", "龙虾", "小龙虾",
    "牡蛎", "生蚝", "蚝油", "蛤蜊", "花甲", "扇贝", "贝类", "贻贝",
    "青口", "鱿鱼", "墨鱼", "章鱼", "海鲜",
    "エビ", "えび", "海老", "カニ", "かに", "ロブスター", "貝", "貝類",
    "ホタテ", "牡蠣", "アサリ", "ムール貝", "イカ", "タコ", "オマール海老",
    "새우", "새우젓", "대하", "꽃게", "대게", "킹크랩", "랍스터", "게살",
    "게장", "조개", "바지락", "홍합", "가리비", "굴", "굴소스", "생굴",
    "석화", "오징어", "문어", "낙지", "주꾸미", "해산물", "조개류", "전복",
    "กุ้ง", "กุ้งสด", "กุ้งแห้ง", "ปู", "ปูทะเล", "ปูนิ่ม", "ปูม้า", "ปูไข่",
    "กั้ง", "หอย", "หอยนางรม", "หอยแมลงภู่", "หอยเชลล์", "หอยลาย",
    "หอยแครง", "ปลาหมึก", "หมึก", "กะปิ", "น้ำมันหอย", "ซอสหอยนางรม",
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

EXCLUSIONS = (
    # "蟹味菇" is a mushroom (shimeji), not crab.
    "蟹味菇",
)

CATEGORY = Category(
    key="shellfish",
    label="Shellfish",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
