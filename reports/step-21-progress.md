# Step 21 progress

Branch `step-21`. It is merged into `main` only at "ship it" (pushing to `main` changes production's job).

## Done
- **Part 1: audit (2026-11-29).** `reports/step-21-audit.md`. The owner approved the plan and chose English for
  his account (the only Armenian reader; no French readers).
- **Part 2 on staging (2026-11-29).** French and Armenian removed; paid key never for pass 1, editor cap $0.05;
  pass 1 at most 2 Groq calls a run; 3 h expiry; main key alert; paid-spend alert only near the cap; Admin
  "Last 7 days" lines; 96 fr/hy branding files deleted. Tests: Python 223, Worker 373, click-through 188 of 188.
  Staging: migration, Worker `23b0d1ba`, TEST bot set up, api-check 11/11, one real job run (editor ok on the paid
  key for $0.0066, a Russian translation for $0.0011, no paid pass-1 call). Report: `reports/step-21-stabilize.md`.

## Next
- After "ship it": migrate-step21 (production) BEFORE deploy:prod, setup-bot, merge to main, watch 3 runs.

## Waiting on the owner
- **A new free Gemini key** (steps in `OWNER_GUIDE.md`, "Main Gemini key"). The main key still answers 402.
- Try staging on the TEST bot, then "ship it".
- Re-render the branding listed in the report (bot profile previews in BotFather).
