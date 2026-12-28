# Usability test: menu scanner (one page)

**Goal.** Check that a first-time user in a restaurant can see the worst finding
and understand what was checked. Use a phone, one hand. Target: worst finding
understood within 3 seconds after results appear.

**People and ethics.** 3–5 people, about 20 minutes each. Use pretend scenarios
("Imagine you avoid onion, garlic, and peanuts"). Do not collect real allergy or
health details. Ask permission to watch and take notes. Stop if someone is
uncomfortable. Say this is a prototype and not medical advice. Do not give
allergy advice.

**Setup.**

- Participant's own phone (or a 375px browser window), one hand, normal light.
- App open in a fresh browser tab or incognito window, so the first-run step shows.
- One sample menu ready as a photo, plus one as text.
- One record line per participant (table below).

## Tasks (read aloud, do not explain the UI)

1. **First scan (2 min).** "You must avoid onion, garlic, and peanuts. Start from
   the home page and get a result for this menu." Watch: do they find the photo
   button first? Do they see or skip "What do you avoid?"? Time to first result.
2. **Worst dish (1 min).** "Which dish should you avoid first, and why?" Watch:
   time to name it and point to the reason. Can they see the verdict text (not
   just colour), the matched term, and the disclaimer? Goal: 3 seconds or less.
3. **What was checked (1 min).** "What did it check for, and in which languages?
   Now scan a second menu by pasting text." Watch: do they find "Checking for",
   the profile, and the coverage line? Do they find "Scan another menu"? Do they
   read "No known triggers found" as guaranteed safe? It is not.
4. **Photo review (optional, 1 min).** Scan a photo. "What does the warning say?
   Would you trust the text without checking it?" Watch that they see the review
   step and the OCR warning.

## Follow-up questions

- What does "Check with kitchen" mean to you?
- What would make you trust or not trust a result?
- Was anything hidden, cut off, or confusing?

## Record per participant

| ID | Device / mode | Task 1 done | Task 2 time | Task 2 correct | Confusion or quote | Severity |
|---|---|---|---|---|---|---|
| P1 |  |  |  |  |  |  |

Severity: blocker / major / minor.

## What to watch for

- The photo path or the first-run step is missed.
- "No known triggers found" or a filter count is misunderstood.
- The disclaimer or the OCR warning is skipped.
- Small text, missed taps, pinch or sideways scroll needed.
- Dim light or dark mode problems on the phone.

**Close.** Thank them. Remind them it is a prototype. After 3–5 sessions, list
the top 3 issues with severity and fix them before launch.
