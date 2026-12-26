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

`requirements.txt` only lists pytest. The scanner itself uses only the
Python standard library.

## Use on the command line

```bash
.venv/bin/python cli.py "Pesto Pasta" --description "basil, pine nuts, parmesan"
.venv/bin/python cli.py "Vegetable Fried Rice"
.venv/bin/python cli.py "Bawang Goreng"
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
