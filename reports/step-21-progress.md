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

- **Shipped (2026-11-29).** Migration, Worker, real bot setup, `main` pushed (`ec4d451`).
- **New free Gemini key (2026-11-29).** Probe on gemini-3.5-flash-lite answered 200. Staging run: ok,
  free Gemini only, editor ok (189 scored), Russian 17 of 17, $0 paid. Production: Worker `3fe9371a`, key set in
  `worker-prod` and GitHub.
- **3 production runs on the new key** (no 11:07 run: the 10:57 run was too close):

  | Run | Start (UTC) | Provider | Editor | Scored | Russian made (ok) | Paid | Waiting |
  |---|---|---|---|---|---|---|---|
  | 379 | 12:07 | gemini+gemini-fallback | ok | 144 | 17 (17) | $0 | 0 |
  | 380 | 13:07 | gemini | ok | 157 | 0 (0) | $0 | 0 |
  | 381 | 14:07 | gemini | ok | 140 | 28 (26) | $0 | 0 |

  All status ok, `main_key` not dead, no paid calls since 11:00 UTC.

## Next
- Nothing for Step 21. Watch Admin's "Last 7 days" lines turn green over the coming days.

## Waiting on the owner
- Re-render the branding listed in the report (bot profile previews in BotFather).
