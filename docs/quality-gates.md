# Quality gates and known gaps (Slice 10)

Date: 2026-12-28. Environment: macOS, Python 3.9, local app at
`http://127.0.0.1:8000`, Chromium preview browser at 375px.

## Automated tests

- `.venv/bin/python -m pytest -q` → **202 passed**.
- `tests/test_design_tokens.py` checks text contrast in light and dark mode
  (4.5:1), control edges and focus rings (3:1), the 44px tap target, and the
  reduced-motion rule. New tests cover first-run, input order, dialogs, loading
  regions, error placement, skip-link target, named forms and the results title.

## axe-core audit

Ran axe-core 4.10.2 against the live app by loading a temp copy of the script
from `/tmp` (not added to the project; temp server stopped and removed).

| Page / state | Violations |
|---|---|
| `/` first visit, light mode | 0 |
| `/` first visit, dark mode | 0 |
| `/` results (example menu) | 0 |
| `/` results after fixes | 0 |
| `/upload` review page (real Tesseract OCR) | 0 |
| `/signin`, light | 0 |
| `/signup`, light and dark | 0 |

- Incomplete colour-contrast items appeared only for the two textareas and the
  injected "Freebuff" overlay badge (`html > div`), which is browser chrome, not
  the app. Field and placeholder colours are covered by the token test.
- Not audited live: `/account/delete` and signed-in pages (would need a test
  account in the dev DB). Auth and delete templates were reviewed by hand.

Run again when Node is available (do not add these to project dependencies):

```bash
npx @axe-core/cli http://127.0.0.1:8000/ --exit
npx lighthouse http://127.0.0.1:8000/ --only-categories=accessibility --chrome-flags="--headless" --view
```

Lighthouse CLI audits one URL. Results and review need a manual flow (or a
Playwright script). **Lighthouse was not run: `node`, `npx` and `lighthouse` are
not installed on this machine.**

## Keyboard-only walkthrough (Chromium, 375px)

- Tab 1 = "Skip to content". Enter moved past the account nav to the first main
  control (first-run checkbox). Fixed in this pass: the account nav used to sit
  inside `<main>`, so the skip link landed on "Sign in".
- First-run "Skip" with Enter hides the panel, saves the local flag, moves focus
  to the photo input.
- "Manage" with Enter opens the panel; Tab goes to "New profile"; Enter opens the
  name dialog; focus starts in the name input; Tab loops inside the dialog
  (input → Cancel → Save → input); Escape closes it and returns focus to "New
  profile". No console errors.
- "Scan options" opens with Enter; Tab enters the panel; Escape closes it and
  returns focus to the toggle. Category panel behaves the same.
- Results: Enter on "Contains" sets `aria-pressed="true"`, hides other dishes, the
  live region says "Showing 1 of 4 dishes.", and focus stays on the button.
- Native `<dialog>` focus trap and Escape return were tested for the profile name
  dialog. Upload error and delete confirm dialogs use the same native dialog.

## Reflow and text size

- **320px width:** no horizontal overflow on `/` (initial and results) or the
  review page.
- **200% text size** (injected `html { font-size: 200% }`; all type uses rem): no
  horizontal overflow on `/` and results; headings and buttons wrap; the photo
  button wraps to two lines; no horizontal clipping; filter bar stays full width.
- Not done: real browser 200% zoom (the preview tool cannot set browser zoom).
  Do a manual zoom check in Chrome and Safari before launch.

## Reduced motion

- The CSS rule `@media (prefers-reduced-motion: reduce)` disables all transitions,
  animations and smooth scrolling with `!important`. Only two transitions exist
  (buttons and dish rows); no animations or keyframes. Covered by a static test.
- Not done: live OS-level reduced-motion emulation (the tool cannot emulate this
  media feature). Do a manual check with the OS setting on before launch.

## Screen-reader notes (Chromium accessibility tree)

Verified: one `h1` per page (results uses a visually hidden "Scan results"),
distinct results page title, Account nav outside `main`, labels on all fields,
`aria-label` on the photo, paste and review forms, verdict text next to a hidden
shape marker, filter buttons with `aria-pressed` and counts, live regions
(`filter-status`, loading lines, profile error, empty message, OCR warning),
`role="alert"` on errors, and native dialogs with labelled title and description.

Known limits:

- No real screen-reader run (NVDA, VoiceOver, TalkBack). Only the Chromium
  accessibility tree and axe were used.
- Per-dish text has no `lang` attribute for non-English menus (page `lang="en"`).
  Fixing this needs language detection, which is a logic change.
- The decorative "or" separator is exposed as a separator. Harmless.

## Honest gaps before launch

- Legal review of allergy-data handling is still required.
- Native terms for zh, ja, ko and th are still `TODO(review)`; draft languages
  are not checked by native speakers.
- No real-device photo test on iOS Safari or Android Chrome. The `capture`
  attribute is removed, so both take-photo and choose-photo should appear.
  `<dialog>` needs Safari 15.4+ or Chrome 37+; older browsers show an inline
  error instead of the profile dialog.
- No Firefox or Safari audit; only Chromium was checked.
- Gemini OCR depends on Google and was not tested live; unit tests use a fake
  HTTP client. Real OCR was checked with local Tesseract on a generated image.
- Logged-in pages and `/account/delete` were not axe-audited live.
- Lighthouse not run (Node missing).
- First-run panel is about 450px tall, so on a 375x812 phone the photo form
  starts just below the first screen. After Save or Skip it moves to about 353px.
  Watch this in the usability test.
- No print styles were designed.
