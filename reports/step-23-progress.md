# Step 23 progress

Branch `step-23`. Russian translations and a health check.

## Done
- **Part 1, audit (read only):** `reports/step-23-audit.md`. 96 of 96 runs ok; Russian made in only 38 runs;
  4 of 28 Russian digests wholly in English; the paid cap resets at 00:00 UTC (the Step 22 note was wrong,
  corrected).
- **Owner approved option A** (free Flash-Lite after Hydrogen) on 2026-12-03.
- **Change:** `config/ai_budget.json` `chain.translate_free` = Hydrogen, 3.1 Flash-Lite, 3.5 Flash-Lite (3.8 Flash
  out); docstrings updated. No Worker code change.
- **Tests:** `tests/test_step23.py` (6 tests, all fail on the old config); `tests/test_step20.py` chain test
  follows the config. Python 239 tests, Worker 368, all pass.
- **Notes:** `PROJECT_NOTES.md` (AI section, decision row, known issues, status).

- **Staging:** Worker `81e0917e` deployed, api-check 11 of 11, stories synced (48 h, no AI), ONE job run
  (staging run 480, 17:06 UTC): Russian 13 of 13, but by the paid key ($0.0091): at that hour every free Gemini
  model answered 503 (Hydrogen 503, 3.1 Flash-Lite timeout, 3.5 Flash-Lite 503), so no live Flash-Lite answer
  yet. Meaning check 0 drifted. Report: `reports/step-23-translations.md`. Note sent on the TEST bot.

## Next
- After "ship it": push `step-23` to `main` (job change; the production Worker through the ship guard), then
  watch 3 production runs, one of them between 13:00 and 24:00 UTC.

## Waiting on the owner
- "Ship it", or one more staging run at a calmer hour to see a live Flash-Lite translation first.
