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
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "麸质", "小麦", "小麦粉", "面粉", "面筋", "大麦", "黑麦", "麦芽",
    "麸", "生麩", "グルテン", "ライ麦", "デュラム小麦", "セモリナ",
    "밀가루", "소맥", "글루텐", "보리", "호밀", "맥아", "듀럼밀",
    "กลูเตน", "ข้าวสาลี", "แป้งสาลี", "ข้าวบาร์เลย์", "ข้าวไรย์",
    "มอลต์", "เซโมลินา",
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
    # Chinese / Japanese / Korean / Thai (TODO(review))
    "面包": "wheat flour",
    "面条": "wheat noodles are common",
    "饺子": "wheat wrapper",
    "包子": "wheat flour",
    "馒头": "wheat flour",
    "蛋糕": "wheat flour",
    "饼干": "wheat flour",
    "油条": "wheat flour",
    "酱油": "usually contains wheat",
    "パン": "wheat flour",
    "麺": "wheat noodles are common",
    "うどん": "wheat noodles are common",
    "ラーメン": "wheat noodles are common",
    "パスタ": "wheat pasta is common",
    "餃子": "wheat wrapper",
    "ワンタン": "wheat wrapper",
    "天ぷら": "batter contains flour",
    "ケーキ": "wheat flour",
    "クッキー": "wheat flour",
    "ピザ": "wheat crust",
    "しょうゆ": "usually contains wheat",
    "醤油": "usually contains wheat",
    "빵": "wheat flour",
    "국수": "wheat noodles are common",
    "라면": "wheat noodles are common",
    "파스타": "wheat pasta is common",
    "만두": "wheat wrapper",
    "튀김": "batter often contains flour",
    "케이크": "wheat flour",
    "쿠키": "wheat flour",
    "피자": "wheat crust",
    "간장": "usually contains wheat",
    "ขนมปัง": "wheat flour",
    "บะหมี่": "wheat noodles are common",
    "ก๋วยเตี๋ยว": "noodles may contain wheat",
    "เกี๊ยว": "wheat wrapper",
    "เทมปุระ": "batter contains flour",
    "เค้ก": "wheat flour",
    "คุกกี้": "wheat flour",
    "พิซซ่า": "wheat crust",
    "ซีอิ๊ว": "usually contains wheat",
    "ข้าวโอ๊ต": "often cross-contact with gluten",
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
    # Buckwheat in Chinese / Japanese / Korean (TODO(review))
    "荞麦", "荞麦面", "そば", "蕎麦", "메밀", "메밀면",
)

CATEGORY = Category(
    key="gluten_wheat",
    label="Gluten / wheat",
    kind="allergen",
    direct=DIRECT,
    hidden=HIDDEN,
    context=CONTEXT,
    exclusions=EXCLUSIONS,
    languages=('en', 'id', 'fr', 'es', 'it', 'de', 'zh', 'ja', 'ko', 'th', 'vi'),
)
