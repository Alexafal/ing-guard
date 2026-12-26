"""Small web app around the allium scanner.

Run it with:
    .venv/bin/python app.py

Then open http://127.0.0.1:5000 in your browser.
"""

from __future__ import annotations

import html

from flask import Flask, request

from allium_scanner import scan

app = Flask(__name__)


def _render(result_html: str = "") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Allium scanner</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 640px; margin: 2rem auto; padding: 0 1rem; }}
    h1 {{ font-size: 1.5rem; }}
    label {{ display: block; margin-top: 1rem; font-weight: 600; }}
    input, textarea {{ width: 100%; box-sizing: border-box; padding: .5rem; font-size: 1rem; }}
    textarea {{ min-height: 4rem; }}
    button {{ margin-top: 1rem; padding: .6rem 1.2rem; font-size: 1rem; cursor: pointer; }}
    .result {{ margin-top: 1.5rem; padding: 1rem; border: 1px solid #ccc; border-radius: .5rem; }}
    .RISKY {{ color: #b00020; }}
    .CHECK {{ color: #b26a00; }}
    .LIKELY_SAFE {{ color: #1b6b2f; }}
    ul {{ padding-left: 1.2rem; }}
  </style>
</head>
<body>
  <h1>Allium menu scanner</h1>
  <p>Checks a dish name and an optional description for hidden allium
  ingredients (garlic, onion, shallot, leek, chive, and more).</p>
  <p><strong>LIKELY_SAFE means "no known trigger found". It is not a safety
  guarantee. Always verify with the kitchen.</strong></p>

  <form method="post">
    <label for="dish">Dish name</label>
    <input id="dish" name="dish" required autofocus>

    <label for="description">Description / ingredients (optional)</label>
    <textarea id="description" name="description"></textarea>

    <button type="submit">Scan</button>
  </form>

  {result_html}
</body>
</html>"""


@app.route("/", methods=["GET", "POST"])
def index():
    result_html = ""
    if request.method == "POST":
        dish = request.form.get("dish", "")
        description = request.form.get("description", "")
        try:
            result = scan(dish, description)
        except (TypeError, ValueError) as error:
            result_html = (
                '<div class="result"><p class="RISKY">Error: '
                + html.escape(str(error))
                + "</p></div>"
            )
        else:
            matches = "".join(
                "<li><strong>" + html.escape(match.term) + "</strong> ["
                + match.tier.value + "] " + html.escape(match.reason)
                + (" (negated)" if match.negated else "")
                + "</li>"
                for match in result.matches
            )
            list_html = "<ul>" + matches + "</ul>" if matches else "<p>No matches.</p>"
            result_html = (
                '<div class="result">'
                "<p><strong>Verdict:</strong> "
                '<span class="' + result.verdict.value + '">'
                + result.verdict.value + "</span></p>"
                "<p>" + html.escape(result.message) + "</p>"
                + list_html
                + "</div>"
            )
    return _render(result_html)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
