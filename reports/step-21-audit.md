# Step 21 audit: health of the last 7 days (2026-11-22 to 2026-11-29)

Read only: production D1 (SELECT only), GitHub Actions history, and one tiny Gemini probe (key not printed).
Root causes, ranked by impact.

## 1. The main Gemini key answers HTTP 402 (since 2026-11-23, about 19:00 UTC)
- Probe on 2026-11-29 at about 09:45 UTC (gemini-3.5-flash-lite, 5 tokens): **HTTP 402 "Your prepayment
  credits are depleted"**. The switch to Free has not taken effect for this key.
- 1,028 Gemini calls answered 402 in 7 days, on every model, including pass 1, the editor, translations,
  topic checks and keywords.
- Run providers: groq 126, groq+emergency 12, any free Gemini 30 (all before 2026-11-23 19:00).
- Status ok: 2026-11-22 23 of 24, 2026-11-23 12 of 24, **2026-11-24 to 29: 0 of 130** (all partial).
- No alert names this. `worker/src/watch.js` has no rule for it; the only hint was the "Why" line of the
  daily paid-spend alert.

## 2. The editor starves, so news is late and digests are thin
| Day | Editor failed (runs) | Stories made | Stories scored | Hours to score | Avg age of sent stories | Sent stories over 12 h old |
|---|---|---|---|---|---|---|
| 11-22 | 0 of 24 | 699 | 591 | 0.1 | 3.9 h | 2 of 49 |
| 11-23 | 5 of 24 | 1,138 | 879 | 0.1 | 5.6 h | 8 of 103 |
| 11-24 | 21 of 25 | 595 | 43 | 4.0 | 18.1 h | 51 of 59 |
| 11-25 | 18 of 23 | 953 | 85 | 6.1 | 14.0 h | 22 of 46 |
| 11-26 | 22 of 24 | 953 | 39 | 5.6 | 12.9 h | 19 of 33 |
| 11-27 | 22 of 24 | 1,039 | 78 | 9.6 | 16.0 h | 10 of 16 |
| 11-28 | 22 of 24 | 956 | 84 | 7.4 | 16.1 h | 38 of 47 |

- Digests, 11-25 to 11-28: of 56 due slots, 23 had stories and **33 (59%) were quiet notes**. On 11-23, 10 of 10
  had stories.
- Why: Groq's free daily tokens (about 200k a model) are used up by pass 1. Daily Groq tokens on pass 1:
  qwen3.8-27b 181k to 196k, gpt-oss-120b 146k to 181k, gpt-oss-20b 107k to 146k. Then "every Groq model is out
  for this run" (95 editor calls). The editor on Groq takes at most 8 stories a call, and 0 of 66 qwen editor
  calls and 7 of 63 gpt-oss-20b editor calls succeeded.
- Backlog: about 3,000 items wait at every run (0 to 13 before), and **2,379 to 3,486 items a day expire
  unprocessed** (0 before 11-24). Each run resends the old backlog first, by topic and tier.

## 3. The paid emergency key's daily cap is used up in the first hour, mostly on pass 1
| Day | Paid calls | Spent | Last paid call (UTC) |
|---|---|---|---|
| 11-24 | 11 | $0.0880 | 16:11 |
| 11-25 | 13 | $0.0882 | 10:10 |
| 11-26 | 7 | $0.0875 | 01:09 |
| 11-27 | 8 | $0.0807 | 01:08 |
| 11-28 | 8 | $0.0887 | 01:09 |
| 11-29 | 8 | $0.0877 | 01:09 |

- Cap reached on **6 of 6 days**. By kind in 7 days: pass 1 $0.27, editor $0.19, translations and checks $0.06.
- After that, 434 translation calls were refused ("daily cap $0.10").
- Translations made: Russian 49 (11-22), 95 (11-23), then **1, 17, 0, 12, 0, 0**; Armenian 67 (11-23), then
  12, 18, 0, 0, 0, 0. French 0 (no reader).
- **19 digests went out wholly in English** to Russian or Armenian readers (12 Russian, 7 Armenian), out of
  about 38 non-English digests with stories. digest_holds: 14 rows since 11-24.
- Rejected by checks in 7 days: 1 (Russian, a number); 13 meaning-check calls. So the "wrong translations" are
  mostly (a) English digests where Russian or Armenian was expected, and (b) the old Armenian made by Groq
  before Step 20 (68 of 80 never redone).

## 4. French and Armenian add work for one reader
- Users 5, active 4. Reader language: ru 3, en 1, **hy 1 (the owner; Telegram language en)**, **fr 0**.
- Each translation batch is made twice (ru, hy), each with a meaning check. Owner's choice: move to English.

## Not causes
- **GitHub timing:** 178 hourly runs, 177 started at :07 (the Worker's dispatch). One GitHub HTTP 500 at 11-25
  16:07 UTC, covered by a run at :43. Backup schedule: 21 runs, all fine. Duration: average 158 s, max 674 s.
- **Digest sending:** every digest went out 11 s after its slot (the owner's 71 s: 3 readers a tick).
  Due 14 a day, sent 14 a day; 0 failed, 0 blocked. Nothing over 10 minutes late, nothing missing.
- **D1:** reads 0.76M to 1.0M a day (15 to 20% of 5M), writes 22k to 36k (22 to 36% of 100k).
- **Worker:** 2 Worker errors in 7 days (one sample to a reader who had blocked the bot, one GitHub 500).
  CPU was not measured: the D1 token has no Analytics permission (Cloudflare > Workers > axiom-news > Metrics
  shows it).
- **Custom topics:** Google answered 429 on 18 runs (known, low impact).

## Conclusion
One broken key (1) leaves Groq doing all the work. Groq has room for pass 1 only (2), and the safety-net key is
spent on pass 1 before translations get any (3). Digest timing, GitHub and D1 are healthy.
