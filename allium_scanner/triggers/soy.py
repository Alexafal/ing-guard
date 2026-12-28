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
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "大豆", "黄豆", "毛豆", "豆腐", "豆浆", "豆豉", "味噌", "纳豆",
    "酱油", "生抽", "老抽", "豆油", "腐竹", "豆干", "豆皮", "豆奶",
    "黄豆酱",
    "枝豆", "豆乳", "納豆", "醤油", "しょうゆ", "きな粉", "きなこ",
    "油揚げ", "厚揚げ", "湯葉", "たまり醤油", "おから", "豆もやし",
    "대두", "두부", "두유", "된장", "간장", "청국장", "낫토", "미소",
    "콩나물", "메주", "순두부", "유부", "콩기름",
    "ถั่วเหลือง", "ซีอิ๊ว", "เต้าหู้", "นมถั่วเหลือง", "มิโซะ", "นัตโตะ",
    "เต้าเจี้ยว", "น้ำมันถั่วเหลือง", "ถั่วแระญี่ปุ่น",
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
    # Korean bean words and Thai soybean pastes (TODO(review))
    "콩": "Korean word for bean; often soybean",
    "고추장": "often contains soybean",
    "쌈장": "soybean paste",
    "ซอสเต้าเจี้ยว": "fermented soybean sauce",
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
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
