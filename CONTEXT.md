PROJECT UPDATE: The scanner is expanding from allium-only to a multi-category
"strict-ingredient scanner". Users choose which categories to avoid (allium,
common allergens, later diet categories). Wording rule: we flag INGREDIENTS found
in text. We cannot detect cross-contact or certification. Never say "safe",
"allergen-free", or "halal-safe". Selected categories are health data: store
nothing server-side for now.

PROJECT UPDATE: Multilingual + personalisation. Rules:
- We support a DECLARED list of languages, each marked reviewed or draft.
  Text we can't read must NEVER yield LIKELY_SAFE. Show language coverage
  on every result.
- All lexicons are scanned together (no reliance on language detection to match).
- Normalization is script-aware and length-preserving (offsets must stay valid).
- Personalisation may ADD flags; it must never suppress a built-in trigger.
- Allergy profiles are health data: minimal collection, no logging, no menu
  text stored by default, account deletion + export required before launch.
- No machine translation of menu text in the matching path.
Prompt: multi-category expansion

PROJECT UPDATE: Slice 8 local personalisation. Rules:
- Profiles live in the browser (localStorage), versioned JSON with migration.
- Strictness changes wording/order only; never downgrades a verdict.
- Custom terms are add-only DIRECT-tier flags; never suppress built-in triggers.
- No regex compilation of user input (ReDoS-safe, escaped).
- Server receives profile settings per request, validates, stores nothing.

PROJECT UPDATE: Slice 9 accounts (self-hosted minimal sign-in). Rules:
- Accounts are health data. Collect only email + password hash.
- Passwords use Argon2 (argon2-cffi). Never store or log plain passwords.
- Sessions are random opaque tokens. Store only a SHA-256 hash in the DB.
- Session cookies are HttpOnly and SameSite=Lax; Secure in production.
- No outside sign-in provider. Account export and deletion are required.
- Delete a user deletes their sessions (ON DELETE CASCADE).
- Database URL comes from DATABASE_URL; default local file data/app.sqlite.
- Password length 10-128 characters. No complexity rules.
- SQLite drops timezone info. Treat naive datetimes as UTC (as_utc) before
  comparing session expiry.
- Sign-in gives the same error for unknown email and wrong password.

PROJECT UPDATE: Slice 9 Step D account routes. Rules:
- Scanner works without an account. Account pages are /signup and /signin.
- Session cookie: HttpOnly, SameSite=Lax, Secure when SESSION_COOKIE_SECURE=1.
- Account POST forms need a CSRF token (double-submit cookie, HttpOnly).
- Never echo a password in HTML. Never log account data.

PROJECT UPDATE: Slice 9 account export and deletion. Rules:
- Export needs a signed-in session and returns JSON with email and created_at
  only. Never include the password hash, session tokens, or token hashes.
- Export responses carry Cache-Control: no-store and Content-Disposition.
- Delete needs a signed-in session, a valid CSRF token, and the password.
- Deleting an account deletes the user and all sessions (ON DELETE CASCADE),
  clears the session cookie, and shows a confirmation page.

PROJECT UPDATE: Slice 9 Step E native terms. Rules:
- Allergen categories include native-script terms for zh, ja, ko, th and list
  those languages so coverage stays full for their scripts.
- New terms are marked TODO(review) until a native speaker checks them.
- Native exclusions guard false positives, for example Thai "ขนม" (snack),
  Thai "ไข่มุก" (tapioca pearls), Korean "들깨" (perilla), Chinese "蟹味菇"
  (shimeji mushroom), and plant milks / nut butters.
- Thai generic nut/bean word "ถั่ว" is HIDDEN (CHECK), not DIRECT (RISKY).

PROJECT UPDATE: Per-account profiles. Rules:
- Profile storage is scoped by account in localStorage: "ing_guard_profiles_v1"
  for signed-out use and "ing_guard_profiles_v1:u:<user id>" for a signed-in
  account. Never use the email in a storage key.
- The review page category key is scoped the same way: "ing_guard_categories"
  signed out and "ing_guard_categories:u:<user id>" signed in.
- Profiles never move between accounts. Account deletion removes that account's
  local profile and category keys from this browser.

PROJECT UPDATE: Slice 10 UI/UX redesign. Rules:
- Design brief is binding: calm, precise tool; one system typeface; one accent;
  no gradients, glows, emoji decoration, hero sections, nested cards or heavy
  shadows; dark mode follows the OS. Verdicts never rely on colour alone (text
  plus shape marker); "No known triggers found" stays muted.
- Every text/background pair in light and dark meets 4.5:1; control edges and
  focus rings meet 3:1. tests/test_design_tokens.py enforces tokens, contrast
  and the reduced-motion rule.
- Results render before the forms. Worst verdict group first (stable sort,
  presentation only), then summary, "Checking for" row, coverage line,
  disclaimer, deduped safety net, sticky filters and dish rows. Never remove
  or weaken the disclaimer, coverage line, OCR warning or review step.
- Input flow: photo first ("Take or choose a photo", no capture attribute),
  scan options behind a disclosure, paste second. First-run category step is
  skippable and remembered only in the browser ("ing_guard_onboarded_v1"); it
  reuses the profile and category storage keys. Do not store it server-side.
- Loading and error messages use role=status / role=alert live regions.
  Profile New/Rename/Delete use native <dialog> elements, not prompt/confirm.
- Account nav sits outside <main>; the skip link targets main content. Forms
  have aria-labels; panels close on Escape and return focus to their toggle.
- Quality checks and known gaps: docs/quality-gates.md. Usability test
  script: docs/usability-test.md.

PROJECT UPDATE: OCR photo handling. Rules:
- Resize photos before OCR instead of rejecting large pixel counts: in the
  browser to at most 2400 px on the longest side, on the server with
  MAX_IMAGE_SIDE (default 2400) and GEMINI_MAX_IMAGE_SIDE (default 2048).
- Images stay in memory only; resizing never writes to disk and never logs.
- Gemini busy or rate-limited responses (429, 503, overloaded) raise
  OcrBusyError. The upload form posts with fetch and shows a pop-up that
  asks the user to wait and try again, instead of navigating to an error page.
- Other upload errors also show in the same pop-up.
