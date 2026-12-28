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
