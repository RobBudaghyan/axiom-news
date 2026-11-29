# Step 21: stabilize (2026-11-29)

Audit first: `reports/step-21-audit.md`. One cause sat under almost everything: **the main Gemini key has
answered HTTP 402 since 2026-11-23** (checked again today: still 402). Without it the job ran on Groq's small free
allowance, which pass 1 used up, so the editor failed and the news reached readers late. The paid key's $0.10 went
to pass 1 by 01:09 UTC every day, so translations stopped.

## What changed (on staging, branch `step-21`)
1. **French and Armenian removed**: picker (English, Русский), dictionaries, translate prompt, glossary, the
   French and Armenian checks, custom topic names (en and ru), tests, Help, README and the owner guide. The TEST
   bot's French and Armenian commands and descriptions are cleared (`setup-bot.mjs`). `migrate-step21.mjs` moves
   fr and hy readers to English and deletes their translations. Production has one such reader: the owner
   (Armenian, Telegram language English), moving to English as he chose.
2. **The paid key never serves pass 1.** The editor may use it up to $0.05 a day (`editor_cap_usd`); translations
   keep the rest of the $0.10.
3. **Pass 1 takes at most 2 Groq calls a run** (was 16). Each Groq model has 200k tokens a day (about 25k an hour
   for all three); pass 1 is ~5.4k a call, the editor ~7.2k.
4. **Items not processed within 3 h expire** (was 24 h): old news is skipped, not sent late, and the backlog is no
   longer resent every run.
5. **Alert "the main Gemini key is refused"** once a day with what to do (the job writes `meta.main_key` each run).
   The paid-spend alert now fires only at 80% of the daily cap.
6. **Admin: "Last 7 days (UTC)"**, one line a day, e.g. `Runs 24/24 on time (23 full) · Digests 14/14 on time ·
   Held 0 · Paid $0.00`. New column `daily_stats.digests_late`.
7. Not changed: the GitHub trigger (177 of 178 runs started at :07) and digest sending (all within 71 s). No
   Cloudflare cron change was needed.

## Before and after
| | Before (production, 24 to 28 Nov) | After (staging run, 29 Nov, key still 402) |
|---|---|---|
| Paid key on pass 1 | $0.27 in 7 days, cap hit by 01:09 UTC on 6 of 6 days | $0 (no paid pass-1 call) |
| Editor | failed 21 to 22 of 24 runs a day | ok: 12 stories scored (paid, $0.0066) |
| Translations | 434 refused for the cap; Russian 0 to 17 a day | 1 of 1 Russian, with the meaning check ($0.0011) |
| Backlog | ~3,000 items resent every run | 922 old items expired, 537 left (3 h window) |
| Reader languages | 4 (each batch translated twice) | 2 |
| Run time | average 158 s | 115 s |

Groq's daily allowance is shared with production, and production had used it up today, so the staging run made
only 15 new stories. **The real fix is the free key**; with it the job made about 880 scored stories a day (23 Nov).

## Tests
- Python 223 (new `tests/test_step21.py`), Worker 373 (new `worker/test/step21.test.mjs`), Mini App click-through
  188 of 188 (the French and Armenian rounds are gone: 248 before).
- Staging: migration run, Worker deployed (`23b0d1ba`), TEST bot set up (English and Russian only), api-check 11 of 11,
  one real job run (above). Digests on staging build in both languages. Today's only qualifying story has no Russian
  translation, so the Russian digest goes out wholly in English, as the never-mixed rule says.

## Branding to re-render (listed, not re-rendered)
The 96 French and Armenian files were deleted (still in git history). These English and Russian ones show the
four-language picker or say French and Armenian:
- `branding/out/preview-en-setup.png`, `preview-ru-setup.png`: the bot profile previews (setup's language step
  shows four buttons). Re-render (`node branding/source/render.mjs previews`) and upload again in BotFather.
- `branding/source/shots/setup-{en,ru}.png` and `branding/marketing/source/shots/settings-{en,ru}-{light,dark}.png`,
  `setup-{en,ru}-{light,dark}.png`: recapture with `capture-app.mjs` (the Mini App now has two buttons).
- Story videos with the language scene or the Settings screen: `story/15s/*/axiom-story-15s-*-{en,ru}.mp4` and
  `story/20s/*/axiom-story-20s-*-{en,ru}.mp4` (12 videos and their first-frame PNGs).
- Carousel slide 4: `feed/axiom-carousel-{en,ru}-4-1080x1350.png` (the language grid; its line is now "In English
  and Russian").
- `whats-new/whats-new-1080x1350.png`, `-1080x1920.png`: the Step 19 card says "now speaks French and Armenian".
  Do not reuse it.
- Not affected: the welcome video (no words, no language step), the Settings preview, share cards, profile photo.

## Shipping order (after "ship it")
1. `cd worker; node scripts/migrate-step21.mjs` (production: adds `digests_late`, moves the owner to English).
   It must run BEFORE the Worker deploy, because the new digest tick writes that column.
2. `SHIP_IT=yes npm run deploy:prod`, then `node scripts/setup-bot.mjs` (clears the real bot's fr and hy texts).
3. Merge `step-21` into `main` and push (the job change).
4. With the new key: `set_secrets.py worker-prod` and `github`.
5. Watch the next 3 production runs.
