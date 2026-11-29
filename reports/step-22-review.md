# Step 22a: independent review (read only)

Date: 2026-11-29. Reviewer: a fresh session that did not write the code.
Nothing was changed: no code edits, no git writes, no deploys, no job runs, no AI calls.
Production D1 was read with SELECT only (about 28k rows read, 0 written).

Marks: **SAFE** = pure cleanup, no behaviour change. **CHANGES BEHAVIOUR** = needs staging first.

---

## 1. Wrong merges (production D1, last 7 days)

**Numbers**
- 6,688 stories created; 1,254 have 2+ articles; 3,330 articles sit in those stories.
- Pass 1: 109 English articles share no word with their story's headline or summary. Read by hand,
  about 45 of them are clearly in the wrong story (about 35 stories).
- 1,687 Russian or Armenian articles sit under English stories (764 stories). A random sample of 70
  had about 6 wrong (about 8%), so roughly 130 more.
- **About 150 to 180 wrong articles in 7 days, about 5% of all attached articles.**
- Editor merges: 225 in 7 days; 27 share at most one word; about 10 to 12 are clearly wrong.

**Five examples**
1. **S14541** (14 articles, one Groq call): "US prepares higher tariffs on China..." also holds
   "Anthropic stock falls below IPO price", "Iranian top brass warns...", "Russian army to develop
   its own tech expertise", Saudi 2027 budget, an ECHR migrant ruling and Iraqi drone platforms.
   A roundup, which the prompt forbids.
2. **S13806** "Tajikistan notifies UN of withdrawal from ICC" also holds WSJ "Volatility Dents
   Consumer Mood of Wealthier Americans".
3. **S14410** "Trump overrides Nvidia board to restore Jensen Huang" also holds Bloomberg
   "Treasuries Advance as Cheaper Oil Alleviates Inflation Concerns".
4. **S13510** "Iran says it will closely monitor TRIPP" also holds two 168.am pieces in Armenian
   about gas supplies in the region (an Armenian article under an unrelated English story).
5. **S19072** "UAV attack on Tolyatti causes no casualties" also holds Interfax "417 drones shot
   down over Bryansk region in a day" (a Russian article, a different event).
   Editor example: **S12830** "Race for next UN chief nears deadlock" merged into **S12380**
   "Russian vessel towed from Finnish waters".

**Likely cause**
- The prompt is already clear (`prompts/story_batch.md:28-43`: same concrete event only, no
  roundups, "when unsure, keep the items apart"). The models break it.
- Groq made 501 of 593 successful pass-1 calls this week (the main Gemini key is on 402). It
  served 23 of the 31 bad stories I traced. Groq sees only 10 existing stories and ~30 items a
  call, and its smaller models (qwen3.8-27b, gpt-oss-20b) group more loosely.
- **The code never checks membership.** `relevance()` (`job/run.py:114`) already finds an English
  title with no word in common with the summary, but it is used only to choose the link
  (`run.py:469`, `run.py:489-495`). The wrong article stays in the story. For non-Latin titles it
  returns "can't tell" (`run.py:119`), so Russian and Armenian articles are never checked.
- The same gap exists for the editor merge: `job/editor.py` accepts any merge of up to 4 ids.

**Fix** (CHANGES BEHAVIOUR, Batch 3)
- In `Job.apply` (`run.py:454`): an English article with `relevance == 2` against the story's
  summary, headline and description becomes its own story (pass-1 importance kept) instead of
  joining. If more than half of a new story's articles fail, split it.
- For Russian or Armenian titles: compare numbers and glossary names (both already in code:
  `config/glossary.yaml`, the translate number check). No shared number or name and a different
  number present: treat as a mismatch.
- Editor merge: refuse when child and parent share fewer than 2 rare words (reuse the weights of
  `job/dupes.py`).
- Risk: a few true duplicates stay apart (the editor merges most of them later). Gain: about 150
  wrong attachments a week, and no more lost news hidden inside a bigger story.
- Measure first: replay this week's stories through the check on staging and count both errors.

---

## 2. Code findings, ranked by impact

### High

**H1. Two owner alerts for one problem at :07.** CHANGES BEHAVIOUR.
- `worker/src/index.js:108-111` runs `runTick` with `health: sw.alerts` on both crons
  (`* * * * *` and `7 * * * *`, `wrangler.toml:23`). Both read the same `alert_days` row
  (`cron.js:172-180`) before either writes it, so a problem first seen at :07 can alert twice.
  `no_run` crosses its 2 h line right around :07.
- Fix: health and alerts only on the hourly cron (or only on the minute cron, not both).
- Risk: a stuck-job alert can come up to an hour later. Gain: no double alerts, about 8.6k fewer
  statement runs a day (3 health statements a minute, both copies).

**H2. Pass 1 has no membership check.** See section 1. CHANGES BEHAVIOUR.

**H3. Announcements are lost on a temporary Telegram error.** CHANGES BEHAVIOUR.
- `worker/src/announce.js:186-196`: the claim row is written before sending; any failure sets
  `ok = 0` and the reader never gets it. `TelegramError.retryAfter` (`telegram.js:8`) is never read.
- Fix: on an error other than 403, delete the claim so the next tick retries.
- Risk: low (the claim still stops double sends). Gain: no silently skipped readers.

**H4. No timeout on Telegram and GitHub fetches.** CHANGES BEHAVIOUR.
- `worker/src/telegram.js:13` (`tgCall`, every send), `github.js:8`, `usage.js:102`. Only
  `custom.js:280` has one. A hung Telegram call stalls the sequential send loop (`cron.js:133`).
- Fix: `signal: AbortSignal.timeout(8000)` in `tgCall`.
- Risk: low. Gain: a tick cannot hang.

**H5. A non-JSON 200 answer crashes pass 1 instead of falling back.** CHANGES BEHAVIOUR.
- `job/ai.py:202` (Gemini) and `ai.py:311` (Groq) call `resp.json()` unguarded. `GroqPool`
  (`chain.py:81`) and `run_ai` (`run.py:356`) catch only `AIError`, so the run fails.
- Fix: wrap as `AIError(kind="invalid")`. Risk: none. Gain: one fewer way to lose a run. +4 lines.

**H6. D1 retries can duplicate stories.** CHANGES BEHAVIOUR.
- `job/d1.py:56-77` retries any request after a timeout or 5xx, including
  `INSERT INTO stories ... RETURNING id` (`run.py:473`), which has no conflict guard. If the first
  try reached D1, the story is written twice.
- Fix: no retry after a timeout for batches with an INSERT into `stories`, or a unique key per
  run and item. Also: no sleep after the last attempt (`d1.py:77`, 6 s wasted), and a non-JSON 4xx
  raises `ValueError` not `D1Error` (`d1.py:64`).
- Risk: low. Gain: no duplicate stories after a slow D1 answer.

### Medium

**M1. The paid key's per-run call cap does nothing.**
- `job/config.py:84-85` (`emergency_max_chunks=2`, `emergency_chunk_tokens=14000`) feed only the
  paid plan (`run.py:978-979`). Only `run_ai` reads `max_chunks`/`budget_tokens`, and it skips
  paid plans (`run.py:328-331`). The editor loops up to `editor_max_calls=4` (`editor.py:754`)
  regardless. The comment "calls of the paid key's plan per run" is false.
- Fix: delete both settings and `tests/test_step20.py:353,356` (SAFE), or make the editor honour
  `plan.max_chunks` (CHANGES BEHAVIOUR). The dollar caps still protect the money today.
- Gain: one less false safety net, ~6 lines.

**M2. Reminder query scans all users every minute.** CHANGES BEHAVIOUR.
- `worker/src/onboard.js:73-77`, run every minute (`cron.js:88`). Its filters have no index
  (`db/schema.sql:35` has only `idx_users_next`). 5 users today, so tiny now; at 200 users about
  288k rows read a day.
- Fix: run it every 10 minutes (`now % 600 < 60`) or add a partial index.
- Risk: a reminder up to 10 minutes later. Gain: D1 reads that grow with users.

**M3. Blocked readers stay "due" for ever.** CHANGES BEHAVIOUR (stored data only).
- Blocking sets `blocked = 1` in 4 places (`cron.js:138`, `bot.js:114`, `onboard.js:109`,
  `announce.js:194`) but leaves `next_digest_at` in the past. `DUE_SQL` and `DUE_CUSTOM_SQL`
  (`cron.js:16-22`) walk the index past every blocked row, twice a minute. 0 blocked today.
- Fix: one shared `blockUser` statement that also sets `next_digest_at = NULL` (`/start`
  recomputes it, `bot.js:162`). Gain: removes 3 duplicates too.

**M4. The job can exit with no message.** CHANGES BEHAVIOUR (logging only).
- `job/run.py:1016-1019` catches `Exception` and returns 1 with no output. `Job.run` logs its own
  errors, so this hides only errors in the `Job(...)` constructor (topics, sources, prompt loading)
  and the first `INSERT INTO job_runs` (`run.py:739`, before the `try`).
- Fix: print `traceback.format_exc()` in `main`. Risk: none.

**M5. Broad excepts that hide bugs.**
- `job/custom.py:617` (`backfill_keywords`): a code bug looks like a provider failure and costs one
  AI call per provider per topic every run. Narrow to `(ai.AIError, ValueError)`. CHANGES BEHAVIOUR.
- `job/chain.py:170` (`SpendGuard.load`) fails closed silently: broken SQL would turn the paid key
  off for good with no message. Log it. SAFE.
- `job/run.py:401` (`followed_topics`) falls back silently. Log it. SAFE.
- Worker: `feedback.js:43` and `usage.js:112` swallow failed sends; `api.js:211`,
  `announce.js:105,167,219` parse JSON unguarded. SAFE to add `errorStatement` logging.

**M6. Groq traffic is undercounted.**
- One `GroqPool.generate` can make up to 3 models x 4 rounds of HTTP requests (`chain.py:65-113`)
  but is logged as one call under the last model (`run.py:357,372`). `groq_max_chunks_per_run=2`
  counts these "calls". The guard and Admin see less than Groq sees.
- Fix: log each pool attempt. CHANGES BEHAVIOUR (logging). Gain: honest Groq numbers.

### Low (efficiency)

- **L1.** Pass 1 reads the existing stories twice before the first chunk (`run.py:335` and `:344`).
  Reuse the first read for chunk 1. SAFE, one D1 read per plan.
- **L2.** The editor reloads the same articles for every free Gemini plan in a round
  (`editor.py:723`). Cache by ids. SAFE, up to 3 D1 batches a round in an outage.
- **L3.** `prune_daily` returns every deleted id just to count them (`run.py:717-730`, 9 deletes).
  Use `meta.changes`. SAFE.
- **L4.** Pending items are sorted in SQL and again in Python (`run.py:292,294`). SAFE.
- **L5.** `SELECT *` on the minute path (`cron.js:17`, `onboard.js:29`, `announce.js:104`) pulls
  unused columns (`max_stories`, `format`, `paused`...). List the columns. SAFE, small CPU gain.
- **L6.** `parseList(c.topics)` runs twice per candidate (`digest.js:163,180`), up to 120
  `JSON.parse` a due reader. Parse once. SAFE.
- **L7.** Admin GET runs 37 statements (`api.js:346`); `RUN_STATS_SQL` twice (`admin.js:85-86`);
  `admin.js:83` is a subset of `:123`. Owner only, low priority. SAFE.
- **L8.** `warmup.js:47` swallows failures silently; add a `console.log`. SAFE.
- Intl and regex use in the Worker are fine (fixed offsets, literal regexes only).

### Needless complexity in the AI chain (job/ai.py, job/chain.py)

How a call flows today: free Gemini models one by one (503 retried after 5, 15, 30 s while the
run's 150 s retry budget lasts), then the Groq pool (3 models in rotation, up to 4 rounds), then
the paid key under dollar caps (never pass 1; editor capped at $0.05 a day). It works; the
complexity is in state kept in several places:

- **C1.** Groq pacing in 4 places: `run.py:346-347`, `editor.py:676-677`, `translate.py:618-619`
  (never true: no Groq in translations) and `GroqProvider.wait_for_tokens` (`ai.py:271-280`)
  repeating `GroqPool._room` (`chain.py:45-52`). Fix: pace inside `GroqPool.generate`, drop
  `ProviderPlan.reply_tokens`. SAFE, ~25 lines.
- **C2.** "Translations never use Groq" in 3 places: the chain is built without Groq
  (`run.py:967-983`), `PlanList.__init__` filters it again (`run.py:143`), and `translate.py:449-450,
  522-524` skip `"groq"` once more. Keep one. SAFE, ~5 lines.
- **C3.** Providers told apart by name strings (`"groq"`, `"gemini_paid"`) in 5 places
  (`editor.py:712`, `translate.py:449,523`, `run.py:143,448`). Use plan flags. SAFE.
- **C4.** Groq's own 429 wait loop (`ai.py:292-302`, `wait_429`) never runs in production
  (`run.py:963` passes False); only `tests/test_job.py:542` uses it. Remove. ~15 lines.
- **C5.** Three "out for the run" states (`GeminiProvider.dead`, `KeyState.dead`,
  `GroqProvider.dead`) plus `GroqPool.busy_until`/`down`, and three time limits
  (`RetryBudget.deadline`, `run_budget_s`, `pass1_budget_s`). Not wrong, but worth one small
  `RunClock`. The paid key's own 503 retry (`chain.py:208`) ignores the shared retry budget
  (`run.py:976`). CHANGES BEHAVIOUR if unified.
- **C6.** Pool events are built as strings (`chain.py:88-101`) and split apart again
  (`run.py:768-775`). Store `(model, reason)` tuples. `calls_log` is a positional tuple read by
  index (`chain.py:246,249`); a NamedTuple is clearer. SAFE.
- **C7.** "One retry on an invalid answer" is written 3 times (`editor.py:670-702`,
  `translate.py:614-638`, `translate.py:525-544`). One helper. SAFE, ~30 lines.

### Dead code (all SAFE unless noted)

| Where | What | Lines |
|---|---|---|
| `scripts/archive/` | one-off scripts; `step20_meaning_demo.py:53` and `step20_retranslate.py:41` already crash (hy, fr) | 1,661 |
| `worker/scripts/archive/` | one-off scripts | 1,650 |
| `scripts/` | `step19_backfill.py`, `armenia_grouping.py`, `armenia_stats.py` (points to a missing `feed_rates.py`); archive `source_dry_run.py`, `ai_probe.py` and update `docs/ARCHITECTURE.md` | ~330 to 430 |
| `worker/scripts/` | `step16-message`, `step16-replay`, `step16-screenshots`, `step18-screenshots`, `step19-replay`, `step19-topic-check`; migrations already run (`migrate-pause`, `migrate-step19`, `migrate-step21`) move with their tests | ~450 |
| `job/editor.py:771-889`, `:632-649` | Step 8 sandbox `main`, `rescore_topics`, `dry_run` | ~130 |
| `job/translate.py:685-738` | Step 9 samples `main` | ~55 |
| `job/chain.py:161-163,196-197,223` | `SpendGuard.spent_run`, `calls_run`, `refused`: written, never read | 6 |
| `job/run.py:144-146,957,986-987` | `PlanList.spend`, `.budget`, `.forced` never read; docstring advertises them | 6 |
| `job/config.py:113-114` | `translate_groq_batch`, `translate_groq_max_chunks` | 2 |
| `job/ai.py:123,185`; `chain.py:36` | `GeminiProvider.retries`; `GroqPool.max_output_tokens` (use it in C1) | 3 |
| `job/editor.py:39`, `translate.py:52`, `custom.py:415` | unused `DAY`, `MIN_KEYWORDS` | 3 |
| `job/run.py:757-759` | `feed_health.cut`, "shown nowhere yet" (no reader in `worker/src`) | 3 |
| `job/chain.py:237` | `extra["cost_usd"]` duplicates `last_cost` | 1 |
| `job/translate.py:452` | loop over a list of always one chunk | ~5 |
| `worker/src/digest.js:331-345` | `CLASSIC` layout (fold test only) plus numbering in `groupsOf` | ~25 |
| `worker/src/digest.js:236-239` | `clock12` (tests only) | 4 |
| `worker/src/settings.js:34-48` | `roundTimes` (Step 5 migration) | 15 |
| `worker/src/custom.js:22` | `CUSTOM_TAG`, used nowhere | 1 |
| `worker/src/onboard.js:38-39`; `cron.js:63-68` | `opts.labelKey` never passed; `digestExtra(appUrl)` unused arg | 5 |
| `worker/src/bot.js:25-28` | `welcomeText(isNew)` always false in production | ~3 |
| `worker/public/app/app.js:28-32` | `trn`, never called | 5 |
| `paused` column | Pause gone since Step 16; 0 paused users in production; still filtered in `cron.js:16`, `custom.js:566`, `settings.js:105` | ~6 |
| `config/ai_budget.json` | `primary_model`, `reset_tz`, `prices_checked` read by nothing | 3 |
| `.github/workflows/hourly.yml:56-58`, `wrangler.toml:44-46` | model env vars equal to `ai_budget.json` chain: two sources of truth | ~6 |

French and Armenian as reader languages are gone from production code. Armenian script handling
stays (7 Armenian feeds). Dead fr/hy remains are only in comments, archive scripts and tests (below).

### Duplicated logic (all SAFE)

- JSON answer in a code fence, 4 copies: `ai.py:438-447`, `ai.py:450-458`, `editor.py:451-459`,
  `custom.py:578-583`. Keep `parse_json_object(text, key)`. ~20 lines.
- Text cleaning: `ai.clean_summary` (`ai.py:428`) vs `editor.clean_text` (`editor.py:234`);
  Worker `cleanText` 3 times (`digest.js:211`, `custom.js:204`, `announce.js:23`) plus
  `cleanFeedback` (`feedback.js:16`); HTML escape twice (`feedback.js:9`, `digest.js:199`).
- Regexes: `CONTROL`, `NON_LATIN`, the S-id regex (3 copies), 3 stop-word lists
  (`run.py:105`, `dupes.py:27`, `gnews.py:135`), 3 prompt-section regexes.
- Meta upsert SQL: 6 times in the Worker (`health.js:16`, `watch.js:25`, `usage.js:89`,
  `spend.js:114`, `custom.js:651`, `cron.js:194`), 3 times in `run.py` (840, 844, 861).
- Worker JSON helpers, 4 copies (`admin.js:161`, `custom.js:51`, `watch.js:29`, `digest.js:76`).
- `TOPICS_SQL` 4 copies (`cron.js:24`, `api.js:40`, `onboard.js:19`, `bot.js:137`); the
  user+topics+custom read 5 times in `api.js` and `onboard.js`; new-user insert twice
  (`api.js:85-98`, `bot.js:146-158`).
- UTC day string about 8 inline copies; `DAY = 86400` in 7 Worker files.
- `admin.js:8` `D1_FREE` equals `usage.js:9` `D1_LIMITS`.
- Admin buttons in `app.js` (`adminAction` :1181, `userDeleteAction` :1236, `refundAction` :1254,
  `topicAdminAction` :1273): one `adminCall()` saves ~45 lines.
- Debug dumps 3 times (`run.py:432`, `editor.py:819`, `translate.py:640`); digest config loaded
  3 ways (`dupes.py:39`, `translate.py:141`, `custom.py:479`).
- Whole-word regexes use different boundaries (`translate.py:122,241` vs `custom.py:387`):
  pick one (CHANGES BEHAVIOUR slightly).

Estimated ~170 lines (Worker) and ~150 lines (job).

### Functions too long

| Function | Start | Lines | Split |
|---|---|---|---|
| `adminHTML` | `app.js:908` | 272 | one top-level function per section (health, limits, pipeline, AI, feeds, users, custom, announce, feedback, tips, errors) |
| `runTick` | `cron.js:79` | 165 | `readTick`, `sendDue`, `ownerAlerts`, `dailyStats`, `guardAlerts` |
| `handleUpdate` | `bot.js:98` | 123 | `handleStart`, a command table instead of 6 repeated regexes |
| `shapeAdmin` | `admin.js:179` | 98 | `healthPart`, `usersPart`, `d1Part` |
| `Job.apply` | `run.py:454` | 87 | `_insert_new`, `_merge_statements`, `_item_statements` |
| `Job.run` | `run.py:734` | 87 | fetch, AI, post and finish phases |
| `addTopic` | `custom.js:441` | 84 | `preChecks`, `applyAnswer` |
| `run_ai` | `run.py:315` | 75 | `_run_plan`, `_handle_error` |
| `handleApi` | `api.js:306` | 74 | move GET /api/admin to `adminGet()` |
| `Searcher.run` | `custom.py:229` | 64 | `_collect`, `_filter_new`, `_stats` |
| `build_from_env` | `run.py:928` | 61 | `_free_plans`, `_groq_plan`, `_paid_plans` |
| `unknown_facts` | `editor.py:336` | 54 | two helpers |
| `Translator.translate` | `translate.py:437` | 51 | `_whole_retry`, `_tally` |

All SAFE (pure moves). Gain is readability, not lines.

### Misleading names and comments (all SAFE)

- `job/run.py:5-6` and `tests/test_job.py:217`: "older than 24 h"; expiry is 3 h (`config.py:65`).
- `worker/public/app/app.js:1124`: Admin tells the owner announcements go "every 5 minutes"; it is
  every minute (`announce.js:9`). The owner reads this one.
- `admin.js:10-11` says no successful job "in the last 3 hours" while the alert fires at 2 h
  (`health.js:7`). Pick one (CHANGES BEHAVIOUR for the Admin line).
- `cron.js:2-4`: "8 users per tick"; config says 3. `settings.js:3,12`: "pause", "5-min tick".
- `cron.js:78`: "both copies keep daily_stats"; staging has no hourly cron.
- `telegram.js:26,41`: `sendHtml` "for owner alerts, the fold test", "the Settings button";
  both outdated.
- `translate.py:461`, `config.py:115`: French and Armenian examples. `translate.py:11`: "one call
  per language per run" (can be 2 plus a meaning check and a redo).
- `editor.py:15`: "same provider chain as the first pass"; pass 1 never uses the paid key.
- `ai.py:288`: every Groq schema is sent with the name "story_batch".
- `run.py:608-612`: `merged_digest_cfg` merges nothing. `run.py:592`: reads `eligible_rows` that
  `__init__` never sets.
- `custom.js:438-440`: says `addTopic` throws; it returns `{error}`. `custom.js:480`: chain
  description out of date. `config/glossary.yaml:5` documents `check:`, code uses `ru_check`.

### Tests that test nothing (all SAFE)

- Constant asserts: `tests/test_step20.py:353-359` (includes the dead `emergency_chunk_tokens`),
  `tests/test_step21.py:56-60`, `worker/test/design.test.mjs:155-158` (`LAYOUT === RICH`).
- Tests of dead code: `digest.test.mjs:338-361` (`CLASSIC`, `clock12`), `api.test.mjs:163-169`
  (`roundTimes`), `test_job.py:542-551` (`wait_429`), migration tests for migrations already run.
- Always-false fr/hy branches: `worker/test/i18n.test.mjs:246,316,336,393`;
  `tests/test_translate.py:110` (`rows(db, "fr")`); `tests/test_step19.py:89` regex.
- Overlap: `test_job.py:526-533` vs `test_step20.py:104-109`.
- `unittest.main()` in the middle of `tests/test_job.py:560` and `tests/test_custom.py:588`:
  running the file directly skips the classes below it.
- `tests/test_step20.py:363-380` monkeypatches `editor.choose` and only checks its arguments.
- Worker test helpers copied: `env` 11 times, `nowS` 10, `initFor` 8, `api` 5, `telegram` 4,
  `hook` 3. Move to `test/helpers.mjs`: ~70 lines.

---

## 3. Prompts

Tokens counted with the project's own estimate (`job/ai.py:328`: characters/4 Latin, /2.5
Cyrillic). tiktoken is not installed. Calls a day are estimates from the notes and config.

| Prompt | Fixed part | Calls/day | Saving/call | Saving/day | Risk |
|---|---|---|---|---|---|
| `story_batch.md` (pass 1, with topic list) | ~2,411 | ~30 | ~265 | ~8.0k | low |
| `editor.md` (with `READER_BOOST`, `editor.py:153`) | ~4,123 | ~52 | ~465 | ~24.2k | low to medium |
| `translate.md`, translation (ru) | ~822 | ~20 | ~250 | ~5.0k | low |
| `translate.md`, meaning check | ~260 | ~20 | ~15 | ~0.3k | low |
| topic check (`custom.js:92`) | ~1,050 | ~1 | ~10 | small | low |
| keywords (`custom.py:549`), announcement (`announce.js:43`) | ~250, ~170 | <1 | 0 | 0 | none |

**Why it matters more than 12%:** Groq. A Groq pass-1 chunk is 5,000 tokens and the fixed part is
already ~2,600 of it (`config.py:71-74`); an 8-story Groq editor call is ~70% fixed text. Saving
~465 editor tokens fits 1 or 2 more stories per Groq call. Groq's 200k tokens a day per model ran
out in the Step 21 audit.

### story_batch.md (save ~265 a call; risk low)
- **Repeats the topic list:** FILTER lines 53-62 (economy and tech "IS news", gadget reviews not)
  say what `economy_markets` and `tech_ai` in `config/topics.yaml` already say. Replace with one
  line: "Economy and technology news with wide impact IS news (see economy_markets and tech_ai)."
  (~158)
- **Repeated in GROUP:** "attach it to that story" appears twice; merge into one sentence (~34).
- **FILTER repeats TAG:** "Do not create a story for a not-news item" (~19).
- **Code already does it:** the dash rule and "no trailing period" (`ai.clean_summary`,
  `ai.py:428-435`) (~27). In `topics.yaml`, "Ukraine or Iran war also get this tag" is added in
  code (`ai.py:482-483`) (~15).
- **Wrong for Groq chunks:** "a typical batch of 200 items gives 40-100 stories"; shorten to
  "Most stories have a single item. An answer that skips items is wrong." (~27)
- **Keep:** "never a story id in item_ids", "at least one tag", "every id exactly once" (breaking
  them makes items go missing and triggers a resend, `run.py:373`), and the ACCURACY RULE (the
  editor's fact guard trusts the pass-1 summary, `editor.py:475`).
- Do not add more GROUP text: the wrong merges come from the model ignoring it; the fix is in code.

### editor.md (save ~465 a call; risk low for the first group, medium for the second)
Low risk (repeats and code-enforced rules):
- **Examples given twice:** the score scale repeats 7 examples that the topic examples already
  list with both scores (Armenia-Turkey, Russia's terms on Donbas, Hormuz tanker mine, CSTO,
  Turkey-Qatar, Trump meets Putin and Xi, EU demining machine). Delete them from the scale (~110).
- **Code enforces:** "Always +0 for politics_conflicts" (`topic_boost_max` in `config/digest.json`)
  (~22); "no trailing period" (`editor.py:247`); "never more than 4" emojis (`MAX_EMOJIS`,
  `editor.py:43`); the dash rule (`editor.py:237`) (~26 together).
- **Accuracy said twice:** fold the ACCURACY RULE paragraph into one line about headlines (~16).
- **Emoji list** of 21: keep flags and about 9 subject emojis plus one example (~55, more in real
  tokens).
- **Non-event rule twice:** main scale and `READER_BOOST` (same China example); one short line
  in `READER_BOOST` (~32).
- Non-event examples: keep only "tensions continue" (~12); culture: drop 2 of 4 examples (~18).
Medium risk (examples that anchor how strict the score is):
- Drop 9 of the topic-score examples (Armenia: Prosecutor General, court postpones, police detain,
  Foreign Ministry spokesperson, deputy minister, Pashinyan meets India's FM; tech: Nvidia agrees,
  Google adds; economy: mid-size retailer), keeping 3 to 5 per topic (~142). Shorten the
  `READER_BOOST` country list (~32).
- Check: share of stories at 7+ and topic 7+ for one staging day before and after.
- Keep: "every candidate id exactly once", "more than 4 ids is almost always wrong"
  (`editor.py:509-512` drops such a group) and the description accuracy wording (the fact guard
  checks only numbers and names).

### translate.md (save ~250 a call; risk low)
- **French-era text:** rule 4 "every accent, every apostrophe, every letter" was for French
  (`translate.py:461`); shorten to "correct, natural {language}; keep the hyphen in hyphenated
  words" (~34).
- **Code does it:** rule 5 (dashes) is replaced in code (`translate.py:247,256`); delete it (~46).
  Keep the Russian note's line about the subject-predicate dash (a silent comma is bad Russian).
- **Ignored by code:** "If a story has an empty description, give an empty description"
  (`translate.py:256` drops it anyway) (~15).
- Shorter rules 2, 7, 9, 10 and the на Украине note with the same content (~155).
- **Keep:** numbers, glossary names, сводка, на Украине, alphabet, Latin words. Each is checked in
  code (`translate.py:264-292`) and a breach costs a redo call.

### Meaning check
Already lean. Only the step 2 examples could be shorter (~15). Keep "do not look at the original".

**Prompt total: about 37k fewer input tokens a day, about 12% of ~307k fixed-prompt tokens.**
All edits are inside the `## Prompt template` blocks; the loaders need no change. Note:
`tests/test_step19.py` snapshots prompt text and will need updating with any prompt edit.

---

## 4. Totals

| | |
|---|---|
| Lines removable | **about 5,700**: archives 3,311; one-off scripts ~800; dead code ~400; duplicate merges ~320; tests ~120. Without deleting the two archive folders: about 2,400. |
| Prompt tokens saved | **about 37k a day** (~32k at low risk, ~5k more at medium risk) |
| D1 | small today (5 users); M2 and M3 stop reads that grow with users; H1 saves ~8.6k statement runs a day |
| Failures avoided | double alerts (H1), lost announcements (H3), hung ticks (H4), crashed runs (H5), duplicate stories (H6), ~150 wrong attachments a week (H2) |

## 5. Recommended fix order

**Batch 1: SAFE cleanup (one staging deploy, tests must pass unchanged in meaning)**
- Delete `scripts/archive/`, `worker/scripts/archive/` and the one-off scripts; update
  `docs/ARCHITECTURE.md`.
- Remove dead state, dead settings, `CLASSIC`, `clock12`, `roundTimes`, `trn`, sandbox `main`s,
  `rescore_topics`, the `wait_429` path and their tests.
- Merge the duplicate helpers (JSON parse, clean text, meta upsert, TOPICS_SQL, test helpers);
  Groq pacing in one place; "never Groq" in one place.
- Fix the misleading comments and the Admin "every 5 minutes" text.
- Low-risk prompt cuts (repeats and code-enforced rules), with a job run on staging.

**Batch 2: reliability (CHANGES BEHAVIOUR)**
- H1 health on one cron, H4 Telegram timeout, H3 announcement retry, H5 non-JSON as AIError,
  H6 D1 retry guard, M4 traceback, M5 logging, M1 paid cap (delete or enforce), M6 Groq logging.

**Batch 3: quality and growth (CHANGES BEHAVIOUR, measure on staging for a day)**
- H2 pass-1 membership check and editor merge guard (replay this week first).
- Medium-risk editor prompt cuts (compare score spread before and after).
- M2 reminder query and M3 blocked readers; the Admin 3 h vs 2 h line.

Batches 2 and 3 each go to staging first and wait for "ship it".
