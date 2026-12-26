# ing_guard: allium menu scanner

`ing_guard` checks a dish name and an optional description for hidden
allium ingredients: garlic, onion, shallot, leek, chive, and their names
in other languages.

Allium is the plant family that includes garlic, onion, shallot, leek and
chive. Some people must avoid all of it.

## What the result means

The scanner returns one of three results:

- **RISKY**: a direct allium ingredient is in the text. For example, "garlic".
- **CHECK**: a trigger may contain allium, or the dish type often uses it.
  Ask the kitchen. For example, "pesto" or "fried rice".
- **LIKELY_SAFE**: no known trigger was found.

**Important: LIKELY_SAFE means "no known trigger found". It is not a safety
guarantee.** The scanner only reads the text you give it. It cannot know
what the kitchen puts in the pot. Always verify with the kitchen if you
have a serious allergy.

Other limits:

- "Vegetarian" and "vegan" do not mean allium-free. Many vegan dishes use
  onion and garlic.
- The lists are not complete. A trigger can be missing.
- Negation is simple. "Garlic-free" gives CHECK, not LIKELY_SAFE, because
  the menu claim is not proof. A menu claim gives a reason to verify.

## How it works

Each trigger has a tier:

- **DIRECT** (from `DIRECT` in `triggers.py`): the ingredient itself is an
  allium. Result: RISKY.
- **HIDDEN** (from `HIDDEN`): a sauce, paste, stock or dish that often or
  usually contains allium. Result: CHECK.
- **CONTEXT** (from `CONTEXT`): the dish type alone cannot prove or rule
  out allium. Result: CHECK.

"asafoetida" (hing) is excluded from the lists on purpose. It is a resin
from a different plant family (Apiaceae). It is often used as a garlic and
onion substitute in some Indian cooking, but it is not an allium.

## Setup

Use Python 3.9 or newer.

```bash
cd ing_guard
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

`requirements.txt` lists pytest and the web/OCR dependencies (FastAPI,
Jinja2, pytesseract, Pillow). The core scanner uses only the Python
standard library; OCR needs the Tesseract system binary (see above).

## OCR from a photo (Slice 4)

You can scan a photo of a menu instead of typing:

```bash
.venv/bin/python cli.py --image menu.jpg
```

This uses Tesseract OCR, which runs on your own machine. No image and no
text leaves the machine. Because OCR can misread letters ("garlic" read as
"gartic"), every result from a photo carries `source="ocr"` and the CLI
prints this warning:

```
Text was read from a photo. Compare it with the menu before trusting any result.
```

### Install Tesseract

Tesseract is a system program, not a pip package. Install it before using
`--image`:

- Windows: `winget install --id tesseract-ocr.tesseract -e`
- macOS: `brew install tesseract`
- Ubuntu / Debian: `sudo apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-ind`

The Indonesian language pack (`tesseract-ocr-ind`) is required next to
English (`tesseract-ocr-eng`) so Indonesian menu words are read well.
On Windows and macOS, install the Indonesian traineddata file into the
Tesseract `tessdata` folder (see the Tesseract docs).

If Tesseract is not on PATH, set `TESSERACT_CMD` in `.env` to its full
path. In Docker, install Tesseract inside the image; it is not included
by default.

Heavier alternatives, if Tesseract is not accurate enough for your menus:
- EasyOCR (Python, GPU-friendly, heavier install).
- PaddleOCR (strong accuracy, heavier).
- Cloud OCR (costs money, sends the image off the machine).
RapidOCR is now supported as an optional backend. Install it with
`pip install rapidocr onnxruntime`, then set `OCR_ENGINE=rapidocr` in
`.env` or choose it in the web upload dropdown. It is local and free,
and it is often better on menus than Tesseract.

Gemini is also supported as a cloud backend. Set `GEMINI_API_KEY` in
`.env` and choose "Gemini" in the upload dropdown. It sends the photo to
Google and returns a clean list of dishes. The free tier has rate limits.

Tesseract stays the default.

If RapidOCR is still not accurate enough, the next switch target is
PaddleOCR. Fuzzy matching (rapidfuzz, MIT) is a future slice; it can
hide real triggers, so it is not on by default.

## Use on the command line

```bash
.venv/bin/python cli.py "Pesto Pasta" --description "basil, pine nuts, parmesan"
.venv/bin/python cli.py "Vegetable Fried Rice"
.venv/bin/python cli.py "Bawang Goreng"
.venv/bin/python cli.py --image menu.jpg
```

Example output:

```
Dish: Pesto Pasta, basil, pine nuts, parmesan
Verdict: CHECK
Message: Possible allium trigger: pesto. Verify with the kitchen.
Matches:
  - pesto [HIDDEN] (usually raw garlic) - active
```

Exit codes: `0` when the scan runs, `2` when the input is bad.

## Use in Python

```python
from allium_scanner import scan

result = scan("Pesto Pasta", "basil, pine nuts, parmesan")
print(result.verdict.value)      # CHECK
print(result.message)            # Possible allium trigger: pesto. ...
for match in result.matches:
    print(match.term, match.tier.value, match.reason, match.negated)
```

## Edit the trigger lists

Open `allium_scanner/triggers.py`. The rules are in the file header:

- Write terms in lowercase and without accents.
- List the singular form. The checker adds plural handling.
- A term must live in exactly one tier.
- Do not list "red onion" or "garlic powder". "onion" and "garlic" find them.

## Run the tests

```bash
cd ing_guard
.venv/bin/python -m pytest
```

## Old files

The root files `checker.py`, `triggers.py` and `main.py` are an older
multi-allergen design. The scanner package is `allium_scanner/`.
