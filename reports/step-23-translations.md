# Step 23: Russian translations fall back to free Flash-Lite

Owner's choice (option A of the audit, `reports/step-23-audit.md`). On staging, waiting for "ship it".

## Why
- Free Gemini 4 Hydrogen and 3.8 Flash allow **20 requests a day per model** (Google's free tier). A run that
  translates needs at least 2 (translation and meaning check), so they cover about 10 of 24 runs a day.
- The paid key stops at about $0.066 a day (each call reserves a 12,000-token answer) and would reach its $1
  monthly cap about 2026-12-15.
- So from about 13:00 to 24:00 UTC nothing translated: Russian made in 38 of 96 runs, 4 of 28 Russian digests
  went out wholly in English, 15 held stories never reached their readers.

## The change
- `config/ai_budget.json` `chain.translate_free`: **Gemini 4 Hydrogen, then 3.1 Flash-Lite, then 3.5
  Flash-Lite**, then the paid key (3 Flash preview, 3.8 Flash) as before. 3.8 Flash leaves the free
  translation chain (1 success in 4 days). 3.1 Flash-Lite comes first of the two because 3.5 carries pass 1
  and the editor (about 110 calls a Pacific day); 3.1 had about 10.
- No new code path: the Translator already walks the chain in order, and the meaning check runs from the
  translating model on. The code checks (numbers, names, на Украине, alphabet, сводка, Latin words) and the
  meaning check run on every answer, as before. Never Groq.
- The budget guard already counts the Flash-Lite translation calls (both are guarded models, soft limit 250
  a day each); at its level 2 translations wait, never pass 1 or the editor.
- Docstrings in `job/chain.py`, `job/run.py`, `job/translate.py`; `PROJECT_NOTES.md`.
- Expected: Russian in every run (Hydrogen while its 20 last, then Flash-Lite), wholly English digests about
  0, paid about $0 a day, about 50 more free Flash-Lite calls a day.

## Tests
`tests/test_step23.py`, 6 tests, built from the config, **all 6 fail on the old config**:
- the chain order (Hydrogen, 3.1, 3.5, then the two paid models), never Groq;
- the guard counts the Flash-Lite translations;
- a Hydrogen quota 429 hands the batch to 3.1 Flash-Lite, its meaning check runs there, no paid call;
- 3.5 Flash-Lite when 3.1 is out too;
- a Flash-Lite answer with "в Украине" or a wrong number is rejected (with the reason);
- a drifted Flash-Lite translation is redone after the meaning check.

`tests/test_step20.py` chain test now reads the number of free models from the config.
Totals: **Python 239 tests, Worker 368, all pass.**

## Staging
- Worker deployed (`81e0917e`; for the Worker only `config/ai_budget.json` changed, which it reads for its
  guard and paid caps, not for translations). api-check **11 of 11**. Stories synced from production (48 h, no AI).
- **One job run** (staging run 480, 2026-12-03 17:06 UTC): partial in 547 s. Gemini was overloaded at that
  hour: pass 1 and the editor got HTTP 503 from every free Gemini model and finished on Groq; 152 items were
  left pending for the next run (this is the Step 20 chain working, not this change).

### Russian in that run
| | |
|---|---|
| Stories to translate | 13 |
| Translated | **13 of 13**, 0 rejected, 0 unanswered |
| Chain tried, in order | Hydrogen: HTTP 503; **3.1 Flash-Lite: no answer in 180 s (timeout)**; 3.5 Flash-Lite: HTTP 503; then paid 3 Flash preview (12 stories) and paid 3.8 Flash (1) |
| Meaning check | 2 calls (paid), 13 checked, **0 drifted**, 0 redone |
| Paid $ | **$0.0091** (4 calls) |

So the run shows the new order live, but **not a Flash-Lite translation**: at that hour every free Gemini
model was busy, and the paid key did the work as designed. Flash-Lite's Russian quality is covered by the
tests and the checks, not yet by a live answer.

### Five Russian headlines next to the English
| English | Russian (paid 3 Flash preview) |
|---|---|
| Trump declares end of Armenia-Azerbaijan conflict during Aliyev White House visit | Трамп объявил о завершении армяно-азербайджанского конфликта во время визита Алиева в Белый дом |
| Two oil tankers strike naval mines and catch fire near Strait of Hormuz | Два нефтяных танкера подорвались на морских минах и загорелись вблизи Ормузского пролива |
| NATO allies announce 400 million dollars in new military aid for Ukraine | Союзники по NATO объявили о выделении 400 миллионов долларов новой военной помощи Украине |
| Russian strikes on Zaporizhzhia region kill six and injure 22 | Российские удары по Запорожской области привели к гибели 6 человек и ранению 22 |
| Russian FSB border guards to leave Armenia borders by 2029 | Пограничники ФСБ России покинут границы Армении к 2029 году |

## Risks and notes
- Flash-Lite writes weaker Russian than Hydrogen. The code checks and the meaning check stay; a rejected
  story is redone the next hour and held from Russian readers meanwhile.
- Google does not show Flash-Lite's real free daily limit; 3.5 Flash-Lite did 122 calls in a Pacific day with
  no 429. If it is lower, the chain moves on to the paid key by itself.
- Seen in the staging run: a Flash-Lite call can hang for the full 180 s timeout during an overload. Not
  changed here.
- After the ship: watch 3 production runs, including one between 13:00 and 24:00 UTC, for Flash-Lite
  translations, meaning-check results and paid $.
