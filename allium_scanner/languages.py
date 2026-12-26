"""Language registry for the multilingual scanner.

Each language is a declared target. A language marked "draft" has not been
reviewed by a native speaker yet.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    code: str
    name: str
    # Unicode script names we treat as belonging to this language.
    scripts: tuple[str, ...]
    status: str  # "reviewed" or "draft"
    # Does the script usually put spaces between words?
    spaced: bool
    negation_before: tuple[str, ...] = ()
    negation_after: tuple[str, ...] = ()


LANGUAGES: dict[str, Language] = {
    "en": Language(
        code="en", name="English", scripts=("Latin",),
        status="reviewed", spaced=True,
        negation_before=("no", "without"),
        negation_after=("free",),
    ),
    "id": Language(
        code="id", name="Indonesian", scripts=("Latin",),
        status="reviewed", spaced=True,
        negation_before=("tanpa", "bebas"),
        negation_after=("free",),
    ),
    "fr": Language(
        code="fr", name="French", scripts=("Latin",),
        status="draft", spaced=True,
        negation_before=("sans", "sans"),
        negation_after=("free",),
    ),
    "es": Language(
        code="es", name="Spanish", scripts=("Latin",),
        status="draft", spaced=True,
        negation_before=("sin",),
        negation_after=("free",),
    ),
    "it": Language(
        code="it", name="Italian", scripts=("Latin",),
        status="draft", spaced=True,
        negation_before=("senza",),
        negation_after=("free",),
    ),
    "de": Language(
        code="de", name="German", scripts=("Latin",),
        status="draft", spaced=True,
        negation_before=("ohne",),
        negation_after=("frei",),
    ),
    "zh": Language(
        code="zh", name="Chinese", scripts=("Han",),
        status="draft", spaced=False,
        negation_before=("不含", "无", "没有"),
        negation_after=(),
    ),
    "ja": Language(
        code="ja", name="Japanese", scripts=("Han", "Hiragana", "Katakana"),
        status="draft", spaced=False,
        negation_before=("なし", "不使用"),
        negation_after=(),
    ),
    "ko": Language(
        code="ko", name="Korean", scripts=("Hangul", "Han"),
        status="draft", spaced=True,
        negation_before=("없는", "무",),
        negation_after=(),
    ),
    "th": Language(
        code="th", name="Thai", scripts=("Thai",),
        status="draft", spaced=False,
        negation_before=("ไม่ใส่", "ไม่มี"),
        negation_after=(),
    ),
    "vi": Language(
        code="vi", name="Vietnamese", scripts=("Latin",),
        status="draft", spaced=True,
        negation_before=("không",),
        negation_after=(),
    ),
}

# Map our language codes to Tesseract language pack codes.
# Tesseract uses three-letter codes (and script variants such as chi_sim).
TESSERACT_CODES = {
    "en": "eng",
    "id": "ind",
    "fr": "fra",
    "es": "spa",
    "it": "ita",
    "de": "deu",
    "zh": "chi_sim",
    "ja": "jpn",
    "ko": "kor",
    "th": "tha",
    "vi": "vie",
}

__all__ = ["LANGUAGES", "Language", "TESSERACT_CODES"]
