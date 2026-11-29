# Step 22b: cleanup and reliability (on staging, waiting for "ship it")

Branch `step-22`: Batch 1 `384da08` (cleanup, no behaviour change), Batch 2 `8404bdd` (reliability).
Batch 3 of `reports/step-22-review.md` (membership check, medium-risk editor cuts, M2, M3) is not in
this step.

## Lines removed
| | Lines |
|---|---|
| Whole branch (reports excluded) | 1,252 added, 5,791 removed: **4,539 fewer** |
| Archives and one-off scripts (`scripts/archive`, `worker/scripts/archive`, 11 one-offs) | 4,378 removed |
| Code (`job/`, `worker/src`, Mini App): Batch 1 alone | 971 removed, 660 added: 311 fewer |
| Long files | `run.py` 1,024 to 1,016, `editor.py` 893 to 750, `translate.py` 742 to 646, `digest.js` 677 to 650 |

Batch 2 adds code and tests on purpose (each fix with its test). Tests: Python 223 to 233, Worker
373 to 368: 15 old tests covered only removed code (Python 5, Worker 10); 20 new ones cover the
Batch 2 fixes (Python 15, Worker 5).

What went in Batch 1: dead code and settings (CLASSIC layout, the Step 8 editor sandbox, the Step 9
translate samples, Groq's own 429 wait, unread fields, the old Pause filters, duplicate model
settings), one shared helper each (JSON answers, retry-once, debug dumps, text cleaning, meta
upserts, `TOPICS_SQL`, UTC day, block a reader, the Admin buttons, test helpers), Groq pacing in one
place, "never Groq for translations" in one place, plan flags instead of provider names, three
splits (`Job.apply`, `runTick`, `handleUpdate`) and stale comments, including Admin's "every 5 minutes".
Not split (the closures share too many locals for a pure move): `adminHTML`, `shapeAdmin`, `addTopic`.

## Prompt tokens (fixed part, the project's estimator)
| Prompt | Before | After | Saved a call | Calls a day | Saved a day |
|---|---|---|---|---|---|
| Pass 1 (`story_batch.md` with topics) | 2,278 | 1,998 | 280 | ~30 | ~8.4k |
| Editor (with `READER_BOOST`) | 4,011 | 3,730 | 281 | ~52 | ~14.6k |
| Translation (Russian) | 822 | 564 | 258 | ~20 | ~5.2k |
| **Total** | | | | | **~28k a day** |

Only the low-risk cuts: repeated examples and rules the code already enforces (dashes, trailing
periods, 4 emojis at most, the +0 for Politics). Every rule the review said to keep is still there.

## Bugs fixed (Batch 2), each with a test that fails without it
- **H1** One problem could alert the owner twice at :07 (both crons checked). Now only the hourly
  cron reads and alerts on the job's health; the minute cron reads 3 statements less.
- **H3** An announcement was lost for a reader on a temporary Telegram error. Now 429, 5xx and no
  answer give the claim back and a later tick retries; 403 and other 4xx stay final.
- **H4** Telegram calls had no timeout. Now 8 s (GitHub and Cloudflare calls 10 s).
- **H5** A 200 answer whose body was not JSON crashed the run. Now it is a bad answer: next model.
- **H6** D1 could write a new story twice after a timeout. A write that is not repeatable (a plain
  INSERT, `x = x + ?`) is no longer retried after a timeout or 5xx; 429s still are.
- **M1** The paid key's "2 calls a run" did nothing in the editor. **Enforced** (not deleted): the
  editor now keeps to every plan's `max_chunks`.
- **M4** The job could exit with no message. It prints the traceback now.
- **M5** Silent fallbacks now say why (spend ledger, followed topics, feedback forward, usage alert);
  a bug in the keyword code raises instead of costing one AI call per provider per topic.
- **M6** Groq calls were undercounted (one row for up to 12 requests). Every request is a row now.

## Checks
- Python 233 tests, Worker 368, click-through 188 of 188; no long dash added; secret scan clean.
- Staging: Worker `73fec78b`, `api-check` 11 of 11, stories synced (48 h), ONE real job run.

## Staging run vs production's last 3 runs
| | Prod 380 | Prod 381 | Prod 382 | **Staging 383** |
|---|---|---|---|---|
| Status, run time | ok, 338 s | ok, 362 s | ok, 178 s | **ok, 365 s** |
| Items sent to AI | 176 | 182 | 181 | 233 |
| Stories made / merged into existing | 47 / 25 | 44 / 24 | 68 / 25 | 8 / 131 (see note) |
| Editor: candidates, stories scored | 240, 157 | 240, 140 | 240, 158 | **240, 162** |
| Russian translations made (ok) | 0 | 28 (26) | 0 | **20 (19)** |
| Pass-1 input tokens a call (avg) | 18,674 | 22,804 | 16,262 | 17,549 |
| Editor input tokens a call (avg) | 13,194 | 13,686 | 13,523 | **9,294** |
| Translation input tokens a call (avg) | none ok | 2,433 | none ok | 1,127 |
| Paid $ | 0 | 0 | 0 | 0.0153 |

Notes, plainly:
- **Tokens a call depend on the batch** (items, candidates and their articles), so the averages move
  with the news. The fixed part is what this step changed: 280, 281 and 258 tokens less a call, the
  same in every call. The editor's 30% drop here is mostly smaller candidate texts in this run.
- **8 made, 131 merged** is a staging effect: the sync copies stories but not their items, so the
  job fetched items production had already used and attached them to the copied stories. It also
  made a few duplicates of copied stories (two "oil tankers hit mines in Hormuz" headlines). Not a
  change in this step; production runs never see this.
- **Paid $0.0153**: both free translation models failed on their own (Gemini 4 Hydrogen HTTP 429
  "exceeded your current quota", 3.8 Flash a read timeout), so the chain used the paid key, under its
  caps, as designed. Production's runs 380 and 382 show the same: their 4 free translation calls all
  failed. Worth watching: the new free key may have no quota for Gemini 4 Hydrogen.
- **Quality**: the same editor behaviour (4 rounds, 0 left out, 9 texts stopped by the fact guard)
  and 19 of 20 Russian translations passed every check and the meaning check.

Five headlines from the staging run (score 7):
1. Two oil tankers hit sea mines and catch fire in Strait of Hormuz
2. Ukrainian strike on Russian drone base in Berdiansk kills over 30
3. Explosion at a school in eastern Afghanistan kills 10 and wounds 110
4. Zelensky says Ukraine ready for ceasefire along current front line
5. Labor wiped out in Victorian state election

Three Russian translations from the staging run:
1. Zelensky says Ukraine ready for ceasefire along current front line: "Зеленский заявил о
   готовности Украины к прекращению огня вдоль нынешней линии фронта"
2. EU leaders face difficult negotiations for the 2028-2034 budget: "Лидеры ЕС столкнулись со
   сложными переговорами по бюджету на 2028-2034 годы"
3. Oil tankers hit sea mines in the Strait of Hormuz: "Нефтяные танкеры подорвались на морских минах
   в Ормузском проливе"

## At "ship it"
1. `SHIP_IT=yes npm run deploy:prod` (in `worker/`; the guard checks it is exactly staging's code).
2. Merge `step-22` into `main` and push (this changes production's hourly job, including
   `hourly.yml` without the model variables). No migration, no new secret.
