# Step 22 progress

Branch `step-22`. **Shipped 2026-11-29 16:36 UTC** after the owner's "ship it".

## Done
- **Step 22a (2026-11-29): review**, read only: `reports/step-22-review.md`.
- **Batch 1 (commit `384da08`): cleanup, no behaviour change.** Archives and one-off scripts deleted,
  dead code and settings out, shared helpers, three long functions split, stale comments fixed,
  low-risk prompt cuts. Python 218 tests, Worker 363, click-through 188 of 188.
- **Batch 2 (commit `8404bdd`): reliability.** H1, H3, H4, H5, H6, M1 (enforced), M4, M5, M6, each with
  a test that fails without it. Python 233 tests, Worker 368, click-through 188 of 188.
- **Staging:** Worker `73fec78b` deployed, api-check 11 of 11, stories synced (48 h, no AI), one real job run
  (run 383: ok in 365 s, editor 162 scored, Russian 19 of 20, $0.0153 because both free translation models
  failed on their own). Report: `reports/step-22-cleanup.md`. Note sent on the TEST bot.

- **Production (2026-11-29 16:36 UTC):** owner said "ship it". Worker `2825057b` deployed through the
  ship guard; `step-22` merged into `main` (`2fbbf3a`) and pushed. No migration, no new secret.

- **First 2 production runs after the ship** (read only):

  | | Run 384 (17:07 UTC) | Run 385 (18:07 UTC) |
  |---|---|---|
  | Status, run time | ok, 153 s | ok, 247 s |
  | Stories made / merged | 53 / 23 | 40 / 26 |
  | Editor: candidates, stories scored | 138, 84 | 93, 36 |
  | Russian translations made | 0 | 0 |
  | Pass 1 and editor model | gemini-3.5-flash-lite (free) | gemini-3.5-flash-lite (free) |
  | Paid $ | 0 | 0 |

  No Russian translations, for the same reason as before the ship (runs 380 and 382 also had 0):
  the free key's quota. Gemini 4 Hydrogen answered once in run 384, but its meaning check then hit
  HTTP 429 "exceeded your current quota" on both free models. Otherwise the free models answered 429,
  503 or timed out. The paid key is at its daily cap ($0.0877 of $0.10 spent today), so it is skipped,
  as designed. 26 stories wait. The last Russian translation was made in run 381 (14:07 UTC).
  The paid cap resets at 00:00 UTC (corrected in Step 23: this line said midnight Pacific; that is when
  Google's free quota resets, see `reports/step-23-audit.md`).
  Nothing else is wrong: both runs ok, no errors from the Step 22 changes.

## Next
- Russian translations depend on the free key's quota (Gemini 4 Hydrogen and 3.8 Flash). Owner to
  decide whether that needs a change (for example another free model for translations).

## Waiting on the owner
- Not in this step (Batch 3, later): the pass-1 membership check and editor merge guard, the
  medium-risk editor prompt cuts, the reminder query (M2) and blocked readers (M3).
