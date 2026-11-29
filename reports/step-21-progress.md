# Step 21 progress

Branch `step-21`. It is merged into `main` only at "ship it" (pushing to `main` changes production's job).

## Done
- **Part 1: audit (2026-11-29).** `reports/step-21-audit.md`. The owner approved the plan and chose English for
  his account (the only Armenian reader; no French readers).

## Next
- Remove French and Armenian; AI chain fixes (paid key never for pass 1, Groq shared out over the day,
  3 h expiry); main-key alert; Admin health line; tests; staging deploy and one job run.

## Waiting on the owner
- **A new free Gemini key**: AI Studio > new project with no billing > Create API key > put it in `.env` as
  `GEMINI_API_KEY`. Then tell me; I copy it with `set_secrets.py`.
