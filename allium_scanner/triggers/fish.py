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
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "三文鱼", "金枪鱼", "吞拿鱼", "鳕鱼", "鲈鱼", "沙丁鱼", "凤尾鱼",
    "鳀鱼", "鲭鱼", "秋刀鱼", "带鱼", "石斑鱼", "鱼露", "柴鱼", "鱼丸",
    "鱼饼", "鱼干", "鱼片", "草鱼", "鲤鱼", "鲫鱼",
    "魚", "魚介", "魚醤", "魚肉", "サーモン", "マグロ", "鮪", "鮭",
    "タラ", "鰹", "かつお", "いわし", "アンチョビ", "煮干し", "かつお節",
    "鯖", "鯛", "しらす", "たらこ", "明太子",
    "생선", "어류", "연어", "참치", "대구", "멸치", "고등어", "정어리",
    "장어", "광어", "우럭", "명태", "어묵", "액젓", "가쓰오부시",
    "물고기", "북어", "갈치",
    "น้ำปลา", "ปลาร้า", "ปลาเค็ม", "ปลาทู", "ปลาแซลมอน", "ปลาทูน่า",
    "ปลาโอ", "ปลาไหล", "ปลากะพง", "ปลาเก๋า", "ปลาซาร์ดีน", "ปลาดอลลี่",
    "ทูน่า", "แซลมอน", "แอนโชวี่",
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
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
