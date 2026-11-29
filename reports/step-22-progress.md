# Step 22 progress

Branch `step-22`. Production gets it only after the owner says "ship it".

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

## Next
- Nothing until the owner's check.

## Waiting on the owner
- His check on the TEST bot, then "ship it" (deploy order in `reports/step-22-cleanup.md`).
- Not in this step (Batch 3, later): the pass-1 membership check and editor merge guard, the
  medium-risk editor prompt cuts, the reminder query (M2) and blocked readers (M3).
