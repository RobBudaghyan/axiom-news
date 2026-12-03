# Step 23 audit: Russian translations and health since the Step 22 ship

Window: 2026-11-29 16:36 UTC (Step 22 shipped) to 2026-12-03 16:07 UTC (run 479), 96 runs.
Read only: production D1 SELECT only (about 115k rows read, 0 written) and GitHub Actions history.
No AI calls, no writes, no deploys.

## Summary
- **Every run was ok** (96 of 96), on time, and the editor scored 1,400 to 1,700 stories a day again.
  The main Gemini key works again, so pass 1 and the editor run on free 3.5 Flash-Lite.
- **Russian translations were made in only 38 of 96 runs.** The two free translation models (Gemini 4
  Hydrogen, 3.8 Flash) allow **20 requests a day each** on the free tier. The paid key stops at about
  $0.066 a day. From about 13:00 to 24:00 UTC every day nothing could translate.
- **4 of 28 Russian digests went out wholly in English**, all inside that gap.
- **The paid cap resets at 00:00 UTC** (code and data). The Step 22 note "midnight Pacific" was wrong; the
  free quota is what resets at midnight Pacific (08:00 UTC).

## 1. Runs (GitHub Actions and job_runs)
- GitHub: 96 "hourly job" runs started by the Worker (workflow_dispatch), all success; 6 backup-schedule
  runs, all success (they skip when a run started less than 45 min before).
- job_runs 384 to 479: 96 ok, 0 partial, 0 failed. Every run started at :07 (one at 14:06).

| UTC day | Runs | Ok | Avg time | Max time | Stories made | Stories scored |
|---|---|---|---|---|---|---|
| 11-29 (from 17:07) | 7 | 7 | 136 s | 268 s | 238 | 239 |
| 11-30 | 24 | 24 | 207 s | 568 s | 1,748 | 1,524 |
| 12-01 | 24 | 24 | 173 s | 402 s | 2,004 | 1,692 |
| 12-02 | 24 | 24 | 178 s | 389 s | 1,635 | 1,410 |
| 12-03 (to 16:07) | 17 | 17 | 228 s | 479 s | 1,473 | 1,223 |

- Pass 1 provider: free Gemini in 94 runs (3.5 Flash-Lite, with 3.1 Flash-Lite as fallback in 36 of them);
  Groq helped in 2 runs (12-02 15:07 and 16:07, Gemini 503). Paid key: never for pass 1 or the editor.

## 2. Russian translations
### Free models: a quota of 20 requests a day
Google's 429 answer: `Quota exceeded ... GenerateRequestsPerDayPerProjectPerModel-FreeTier=20`, for both
gemini-4-hydrogen and gemini-3.8-flash. The quota resets at midnight Pacific (08:00 UTC).

| Model (free) | Translate ok | Check ok | 429 quota | 503 | Timeout |
|---|---|---|---|---|---|
| gemini-4-hydrogen | 32 | 15 | 75 | 7 | 3 |
| gemini-3.8-flash | 1 | 1 | 59 | 24 | 8 |

Hydrogen works from the 08:07 run until its 20 requests are used (about 12:00 UTC). 3.8 Flash is almost
never usable: it shares its 20 a day with pass 1's fallback chain, and answers 503 or times out first.

### Paid key: the cap stops at about $0.066, not $0.10
| UTC day | Paid $ (all translations) | Paid calls ok | First "daily cap" refusal | Refused calls |
|---|---|---|---|---|
| 11-29 | $0.0877 (pass 1 and editor, before the ship) | 8 | 17:10 | 20 |
| 11-30 | $0.0638 | 19 | 04:08 | 41 |
| 12-01 | $0.0664 | 23 | 07:09 | 28 |
| 12-02 | $0.0665 | 23 | 05:09 | 37 |
| 12-03 (to 16:07) | $0.0662 | 22 | 12:14 | 11 |

- A real paid translate or check call costs about $0.002 to $0.004. Before each call the guard reserves the
  worst case: the prompt plus the whole 12,000-token answer limit, about $0.036 (3 Flash preview) to $0.045
  (3.8 Flash). Once about $0.06 is spent, no call fits under $0.10.
- Month: November $0.58; December $0.20 in 3 days. At $0.066 a day the **$1 monthly cap is reached about
  2026-12-15**; after that the paid key translates nothing for the rest of December.

### The daily pattern
- 00:00 to about 07:00 UTC: the paid key translates (small batches of 12).
- 08:00 to about 12:00 UTC: Hydrogen translates (batches of 15 to 30).
- **About 13:00 to 24:00 UTC (17:00 to 04:00 in Yerevan): nothing.** Stories wait ("no provider answered",
  11 to 36 stories each hour).

### Totals
- Runs with Russian made: **38 of 96**. Current Russian rows written in the window: 192 (a story translated
  twice keeps one row, so the work done was a little more). By model: Hydrogen 128, paid 3 Flash preview 29,
  paid 3.8 Flash 35. Free 3.8 Flash: 0 rows kept.
- Rejected by the code checks: 12 times, all redone and accepted later (0 rows still rejected).
  Meaning check: it found drift in a few ("'troops' is lost in the translation"), each redone.
- Failed free calls (translate and meaning check): 429 quota x 134, 503 x 31, timeout x 11.

## 3. Russian digests
Russian readers: 3 (2 active with topics, 1 with every topic off).

| Reader | Digests with stories | Wholly English | Stories per digest |
|---|---|---|---|
| Russian reader A (3 a day) | 12 | 1 (12-02 16:00 UTC) | 10.3 |
| Russian reader B (4 a day) | 16 | 3 (11-29 18:00, 11-30 18:00, 12-02 18:00 UTC) | 8.7 |
| **Total** | **28** | **4 (14%)** | 9.4 |

- 24 in Russian, 4 wholly in English, 0 quiet notes. English readers: 6.4 to 9.3 stories a digest.
- Stories held for translation (left out of a Russian digest): 45; 30 went out later, **15 never did**.
- All 4 English digests fell between 16:00 and 18:00 UTC, inside the gap.

## 4. Does the paid cap reset at 00:00 UTC?
**Yes, 00:00 UTC.**
- Code: `job/chain.py:153` `utc_day_start(ts) = ts - ts % 86400`, used by `SpendGuard.load`; the Worker uses
  the same (`worker/src/spend.js:15` `utcDayStart`).
- Data: the first paid call each day is in the 00:07 run (00:08 to 00:12 UTC), right after a day of
  refusals.
- The Step 22 progress note said midnight Pacific; that was wrong (fixed in `reports/step-22-progress.md`).
  Midnight Pacific is when Google's free quota resets, which is why Hydrogen comes back at 08:07 UTC.

## 5. Other checks
- **Alerts:** none sent since the ship. The last was "main Gemini key refused (HTTP 402)" at 11-29 11:07 UTC,
  before the ship. `meta.main_key` is now healthy.
- **Late digests:** 0 (`daily_stats.digests_late`). One digest timed out on 12-03 at 15:00 UTC (Telegram
  call aborted after 8 s, the Step 22 timeout); it was sent on the next tick at 15:01. It counts as
  1 in `digests_failed`.
- **Errors:** job 293 (mostly editor fact-guard drops and "answer left out 1 of 60", known, harmless; and
  the translation "no provider answered"), custom 19 (Google 429 on 18 runs, known), digest 4 (the English
  fallbacks above), Worker 1 (the timeout above).
- **D1:** reads 0.89M to 1.07M a day (18% to 21% of 5M), writes 29k to 34k (29% to 34% of 100k). 11-29 had
  1.23M reads and 57k writes (ship day: deploys and the staging sync).
- **Users:** 7 in production (4 English, 3 Russian), none blocked.

## Conclusion
Only the Russian translations need a change. Two strong free models with 20 requests a day cannot cover
24 runs with a translation and a meaning check each, and the paid key's worst-case reservation stops it
at about two thirds of its daily cap, and soon at its monthly cap.

## Per-run table
"Russian made": current Russian rows written in that run. "Free fails": failed free translation and
meaning-check calls. "Paid refused": paid calls refused by the daily cap.

| Run | Start (UTC) | Time | Status | Pass 1 provider | Scored | Russian made | Translation model | Free fails 429/503/timeout | Paid refused | Paid $ |
|---|---|---|---|---|---|---|---|---|---|---|
| 384 | 11-29 17:07 | 153 s | ok | gemini | 84 | 0 | none | 3/0/0 | 4 | 0 |
| 385 | 11-29 18:07 | 247 s | ok | gemini | 36 | 0 | none | 1/0/1 | 2 | 0 |
| 386 | 11-29 19:07 | 149 s | ok | gemini | 22 | 0 | none | 2/0/0 | 4 | 0 |
| 387 | 11-29 20:07 | 54 s | ok | gemini | 26 | 0 | none | 2/0/0 | 2 | 0 |
| 388 | 11-29 21:07 | 41 s | ok | gemini | 37 | 0 | none | 2/0/0 | 2 | 0 |
| 389 | 11-29 22:07 | 268 s | ok | gemini | 11 | 0 | none | 2/0/1 | 4 | 0 |
| 390 | 11-29 23:07 | 40 s | ok | gemini | 23 | 0 | none | 2/0/0 | 2 | 0 |
| 391 | 11-30 00:07 | 79 s | ok | gemini | 20 | 8 | paid gemini-3.8-flash, paid gemini-3-flash-preview | 2/0/0 | 0 | 0.0199 |
| 392 | 11-30 01:07 | 168 s | ok | gemini | 24 | 15 | gemini-4-hydrogen | 2/1/0 | 0 | 0.01 |
| 393 | 11-30 02:07 | 110 s | ok | gemini | 24 | 1 | gemini-4-hydrogen | 2/0/0 | 0 | 0.0049 |
| 394 | 11-30 03:07 | 88 s | ok | gemini | 24 | 0 | none | 2/0/0 | 0 | 0.0112 |
| 395 | 11-30 04:07 | 69 s | ok | gemini+gemini-fallback | 22 | 1 | paid gemini-3-flash-preview | 2/0/0 | 1 | 0.0098 |
| 396 | 11-30 05:07 | 57 s | ok | gemini | 20 | 0 | none | 2/0/0 | 2 | 0.0081 |
| 397 | 11-30 06:07 | 183 s | ok | gemini | 59 | 3 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 398 | 11-30 07:07 | 244 s | ok | gemini+gemini-fallback | 57 | 0 | none | 1/0/1 | 2 | 0 |
| 399 | 11-30 08:07 | 544 s | ok | gemini | 61 | 0 | none | 0/3/0 | 4 | 0 |
| 400 | 11-30 09:07 | 157 s | ok | gemini+gemini-fallback | 101 | 4 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 401 | 11-30 10:07 | 231 s | ok | gemini+gemini-fallback | 90 | 6 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 402 | 11-30 11:07 | 149 s | ok | gemini | 84 | 8 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 403 | 11-30 12:07 | 288 s | ok | gemini+gemini-fallback | 86 | 0 | none | 1/1/0 | 2 | 0 |
| 404 | 11-30 13:07 | 397 s | ok | gemini | 83 | 0 | none | 0/1/1 | 2 | 0 |
| 405 | 11-30 14:07 | 568 s | ok | gemini-fallback | 103 | 0 | none | 1/1/0 | 2 | 0 |
| 406 | 11-30 15:07 | 249 s | ok | gemini | 115 | 0 | none | 3/0/0 | 4 | 0 |
| 407 | 11-30 16:07 | 168 s | ok | gemini | 99 | 0 | none | 3/0/0 | 4 | 0 |
| 408 | 11-30 17:07 | 247 s | ok | gemini+gemini-fallback | 92 | 0 | none | 3/0/0 | 4 | 0 |
| 409 | 11-30 18:07 | 93 s | ok | gemini | 83 | 0 | none | 2/0/0 | 2 | 0 |
| 410 | 11-30 19:07 | 285 s | ok | gemini+gemini-fallback | 79 | 0 | none | 1/0/1 | 2 | 0 |
| 411 | 11-30 20:07 | 306 s | ok | gemini | 55 | 0 | none | 1/2/0 | 4 | 0 |
| 412 | 11-30 21:07 | 95 s | ok | gemini | 54 | 0 | none | 2/0/0 | 2 | 0 |
| 413 | 11-30 22:07 | 137 s | ok | gemini+gemini-fallback | 44 | 0 | none | 2/0/0 | 2 | 0 |
| 414 | 11-30 23:07 | 64 s | ok | gemini | 45 | 0 | none | 2/0/0 | 2 | 0 |
| 415 | 12-01 00:07 | 100 s | ok | gemini | 35 | 14 | paid gemini-3.8-flash, paid gemini-3-flash-preview | 2/0/0 | 0 | 0.0171 |
| 416 | 12-01 01:07 | 76 s | ok | gemini | 39 | 14 | paid gemini-3-flash-preview, paid gemini-3.8-flash | 2/0/0 | 0 | 0.0113 |
| 417 | 12-01 02:07 | 171 s | ok | gemini+gemini-fallback | 25 | 1 | paid gemini-3-flash-preview | 2/0/0 | 0 | 0.007 |
| 418 | 12-01 03:07 | 35 s | ok | gemini | 14 | 0 | none | 2/0/0 | 0 | 0.0012 |
| 419 | 12-01 04:07 | 34 s | ok | gemini | 15 | 1 | paid gemini-3-flash-preview | 2/0/0 | 0 | 0.001 |
| 420 | 12-01 05:07 | 77 s | ok | gemini | 50 | 1 | paid gemini-3-flash-preview | 2/0/0 | 0 | 0.0074 |
| 421 | 12-01 06:07 | 81 s | ok | gemini | 59 | 4 | paid gemini-3-flash-preview, paid gemini-3.8-flash | 2/0/0 | 0 | 0.0097 |
| 422 | 12-01 07:07 | 129 s | ok | gemini | 68 | 0 | none | 2/0/0 | 1 | 0.0073 |
| 423 | 12-01 08:07 | 138 s | ok | gemini | 87 | 3 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 424 | 12-01 09:07 | 188 s | ok | gemini | 79 | 4 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 425 | 12-01 10:07 | 127 s | ok | gemini+gemini-fallback | 115 | 2 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 426 | 12-01 11:07 | 348 s | ok | gemini+gemini-fallback | 96 | 0 | none | 0/2/0 | 3 | 0.0042 |
| 427 | 12-01 12:07 | 279 s | ok | gemini+gemini-fallback | 123 | 6 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 428 | 12-01 13:07 | 259 s | ok | gemini | 122 | 0 | none | 0/2/0 | 2 | 0 |
| 429 | 12-01 14:07 | 402 s | ok | gemini+gemini-fallback | 114 | 0 | none | 1/1/0 | 2 | 0 |
| 430 | 12-01 15:07 | 252 s | ok | gemini | 75 | 12 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 431 | 12-01 16:07 | 169 s | ok | gemini+gemini-fallback | 109 | 0 | none | 1/1/0 | 2 | 0 |
| 432 | 12-01 17:07 | 125 s | ok | gemini+gemini-fallback | 73 | 0 | none | 2/0/0 | 2 | 0 |
| 433 | 12-01 18:07 | 232 s | ok | gemini+gemini-fallback | 101 | 0 | none | 1/2/0 | 4 | 0 |
| 434 | 12-01 19:07 | 280 s | ok | gemini+gemini-fallback | 81 | 0 | none | 2/0/0 | 2 | 0 |
| 435 | 12-01 20:07 | 141 s | ok | gemini+gemini-fallback | 82 | 0 | none | 2/0/0 | 2 | 0 |
| 436 | 12-01 21:07 | 136 s | ok | gemini+gemini-fallback | 51 | 0 | none | 2/0/0 | 2 | 0 |
| 437 | 12-01 22:07 | 242 s | ok | gemini | 39 | 0 | none | 1/0/1 | 2 | 0 |
| 438 | 12-01 23:07 | 141 s | ok | gemini | 40 | 0 | none | 2/1/0 | 4 | 0 |
| 439 | 12-02 00:07 | 351 s | ok | gemini | 37 | 9 | paid gemini-3.8-flash, paid gemini-3-flash-preview | 1/0/1 | 0 | 0.0193 |
| 440 | 12-02 01:07 | 260 s | ok | gemini+gemini-fallback | 27 | 2 | gemini-4-hydrogen | 1/0/1 | 0 | 0.0005 |
| 441 | 12-02 02:07 | 63 s | ok | gemini | 28 | 0 | none | 2/0/0 | 0 | 0.0041 |
| 442 | 12-02 03:07 | 88 s | ok | gemini | 33 | 2 | paid gemini-3.8-flash | 2/0/0 | 0 | 0.0148 |
| 443 | 12-02 04:07 | 67 s | ok | gemini | 23 | 1 | paid gemini-3.8-flash | 2/0/0 | 0 | 0.0121 |
| 444 | 12-02 05:07 | 104 s | ok | gemini | 13 | 1 | paid gemini-3-flash-preview | 2/0/0 | 1 | 0.0075 |
| 445 | 12-02 06:07 | 116 s | ok | gemini | 43 | 0 | none | 2/0/0 | 3 | 0.0043 |
| 446 | 12-02 07:07 | 74 s | ok | gemini | 62 | 0 | none | 2/0/0 | 3 | 0.0038 |
| 447 | 12-02 08:07 | 249 s | ok | gemini+gemini-fallback | 55 | 4 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 448 | 12-02 09:07 | 389 s | ok | gemini+gemini-fallback | 68 | 12 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 449 | 12-02 10:07 | 262 s | ok | gemini | 91 | 0 | none | 1/2/0 | 4 | 0 |
| 450 | 12-02 11:07 | 235 s | ok | gemini | 71 | 0 | none | 1/1/0 | 2 | 0 |
| 451 | 12-02 12:07 | 226 s | ok | gemini+gemini-fallback | 126 | 0 | none | 1/1/0 | 2 | 0 |
| 452 | 12-02 13:07 | 209 s | ok | gemini | 98 | 0 | none | 1/1/0 | 2 | 0 |
| 453 | 12-02 14:06 | 142 s | ok | gemini | 100 | 0 | none | 1/1/0 | 2 | 0 |
| 454 | 12-02 15:07 | 275 s | ok | gemini+groq | 7 | 0 | none | 1/1/0 | 2 | 0 |
| 455 | 12-02 16:07 | 328 s | ok | gemini+groq | 135 | 0 | none | 2/0/0 | 2 | 0 |
| 456 | 12-02 17:07 | 209 s | ok | gemini | 83 | 0 | none | 1/1/0 | 2 | 0 |
| 457 | 12-02 18:07 | 95 s | ok | gemini | 49 | 0 | none | 2/0/0 | 2 | 0 |
| 458 | 12-02 19:07 | 206 s | ok | gemini+gemini-fallback | 76 | 0 | none | 2/0/0 | 2 | 0 |
| 459 | 12-02 20:07 | 75 s | ok | gemini | 63 | 0 | none | 2/0/0 | 2 | 0 |
| 460 | 12-02 21:07 | 112 s | ok | gemini | 47 | 0 | none | 2/0/0 | 2 | 0 |
| 461 | 12-02 22:07 | 87 s | ok | gemini+gemini-fallback | 39 | 0 | none | 2/0/0 | 2 | 0 |
| 462 | 12-02 23:07 | 40 s | ok | gemini | 36 | 0 | none | 2/0/0 | 2 | 0 |
| 463 | 12-03 00:07 | 114 s | ok | gemini | 51 | 19 | gemini-4-hydrogen | 3/0/0 | 0 | 0.0099 |
| 464 | 12-03 01:07 | 86 s | ok | gemini | 39 | 1 | gemini-4-hydrogen | 3/0/0 | 0 | 0.0042 |
| 465 | 12-03 02:07 | 223 s | ok | gemini | 28 | 1 | paid gemini-3-flash-preview | 1/0/1 | 0 | 0.0038 |
| 466 | 12-03 03:07 | 67 s | ok | gemini | 45 | 1 | paid gemini-3.8-flash | 2/0/0 | 0 | 0.0116 |
| 467 | 12-03 04:07 | 205 s | ok | gemini | 38 | 1 | paid gemini-3-flash-preview | 2/0/0 | 0 | 0.0124 |
| 468 | 12-03 05:07 | 100 s | ok | gemini | 63 | 2 | paid gemini-3-flash-preview | 2/0/0 | 0 | 0.0106 |
| 469 | 12-03 06:07 | 190 s | ok | gemini | 23 | 6 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 470 | 12-03 07:07 | 112 s | ok | gemini | 83 | 2 | paid gemini-3-flash-preview | 2/0/0 | 0 | 0.0063 |
| 471 | 12-03 08:07 | 479 s | ok | gemini | 86 | 1 | gemini-4-hydrogen | 0/1/1 | 0 | 0.0039 |
| 472 | 12-03 09:07 | 134 s | ok | gemini | 90 | 3 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 473 | 12-03 10:07 | 384 s | ok | gemini+gemini-fallback | 88 | 2 | gemini-4-hydrogen | 0/1/0 | 0 | 0 |
| 474 | 12-03 11:07 | 179 s | ok | gemini | 112 | 14 | gemini-4-hydrogen | 0/0/0 | 0 | 0 |
| 475 | 12-03 12:07 | 424 s | ok | gemini+gemini-fallback | 79 | 0 | none | 0/1/1 | 3 | 0.0036 |
| 476 | 12-03 13:07 | 229 s | ok | gemini | 86 | 0 | none | 1/1/0 | 2 | 0 |
| 477 | 12-03 14:07 | 392 s | ok | gemini | 101 | 0 | none | 1/1/0 | 2 | 0 |
| 478 | 12-03 15:07 | 299 s | ok | gemini | 103 | 0 | none | 2/0/0 | 2 | 0 |
| 479 | 12-03 16:07 | 257 s | ok | gemini+gemini-fallback | 108 | 0 | none | 2/0/0 | 2 | 0 |
