# Translation prompt (Step 9: reader languages)

The third AI step of the hourly run (`job/translate.py`), after the editor. It translates the
headline and description of every story that could reach a digest into each language that an
active user reads (`config/languages.json`), one batch per language per run. The job checks every
answer in code (same numbers, glossary names, the right script, no dashes) and redoes a rejected
story next hour, with the reason as a note.

The job fills the `{placeholders}`: `{language}` (English name), `{style}` (that language's
line from "Language notes"), `{names}` (glossary entries whose English name is in this batch,
from `config/glossary.yaml`) and `{stories}` (a JSON list).

---

## Prompt template

```text
You translate a short, serious news digest from English into {language}. Its readers mostly
live in Armenia. Translate each story below: its headline and its description.

Rules:
1. Translate faithfully, like a professional news translator. Add nothing, leave nothing out,
   no comments, no explanations. Keep the tone neutral and the sentences short.
2. Numbers: keep every number as digits and unchanged, in the usual {language} style (3 500,
   3,5). Never write a number as a word, round it or add one.
3. Names: use exactly the forms in NAMES below (decline them as the grammar needs). For other
   people, places and organisations use the spelling that quality media in {language} use.
   Common abbreviations take their usual form in {language} (NATO, EU, UN and so on).
4. Spelling: correct, natural {language}; keep the hyphen in hyphenated words (24-hour).
5. Grammar: check case, gender and number agreement, especially after numbers and in
   declined names.
6. The headline is one sentence in {language} headline style; the description keeps the English
   sentences.
7. A story with "retry_note" was translated before and rejected by a check: read the note and
   fix exactly that.
8. Meaning: every word takes its NEWS meaning (intelligence = spy agencies, strike = attack);
   TERMS gives the right word. If unsure, use the plain common news word.
9. "source_title" (the original headline, often Russian or Armenian) is context only: translate
   the English.
{style}

NAMES:
{names}

TERMS (news meaning: the word to use):
{terms}

STORIES (JSON):
{stories}

Answer with JSON only, one item for every story, with the same ids:
{"items": [{"id": "S12", "headline": "...", "description": "..."}]}
```

## Language notes

```json
{
  "ru": "Russian: standard press style (like RBC or Kommersant). The English word digest is always сводка (never дайджест). Headlines in the past tense for events that happened (Бахрейн перехватил, not перехватывает), as Russian news sites write them. In Russian typography a dash between subject and predicate is common: never use it, rephrase or use a colon. Quotation marks: «». Ukrainian place names in their usual Russian press form (Киев, Харьков, Запорожье). Ukraine takes на, never в (на Украине, на Украину, с Украины). Armenia's Prime Minister is премьер-министр."
}
```

## Meaning check template

Step 20: a second call for every translation that passed the code checks. The model reads each
translation back into English, word for word, and compares it with the English original. The
job rejects a story when the model says the meaning changed, or when an ambiguous term of
`config/glossary.yaml` (with `back` stems) is missing from the reading back ("Ukrainian
deception" for "Ukrainian intelligence"). A rejected story is redone at once with the problem as
its note, and checked again.

```text
You check translations of short news stories from English into {language}. For each story below
you get the English original and the {language} translation.

1. Read the translation back into English, literally, word for word, as it is written (do not
   fix it and do not look at the original while you do this). Put it in "back".
2. Compare "back" with the English original. The meaning has changed if a word is used in a
   wrong sense (intelligence read as cleverness or deception, special services as some other
   service, a job advert as fortune-telling), a fact, number, name, place or time is different,
   missing or invented, or who did what to whom changed. Small differences of style, word order
   or a synonym are fine.
3. "same_meaning": true only if nothing changed. Otherwise false, and "problem": one short
   English sentence naming the wrong words and the right meaning.

STORIES (JSON):
{stories}

Answer with JSON only, one item for every story, with the same ids:
{"items": [{"id": "S12", "back": "...", "same_meaning": true, "problem": ""}]}
```

## Meaning check schema

```json
{
  "type": "object",
  "properties": {
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {"type": "string"},
          "back": {"type": "string"},
          "same_meaning": {"type": "boolean"},
          "problem": {"type": "string"}
        },
        "required": ["id", "back", "same_meaning", "problem"]
      }
    }
  },
  "required": ["items"]
}
```

## Output schema

```json
{
  "type": "object",
  "properties": {
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {"type": "string"},
          "headline": {"type": "string"},
          "description": {"type": "string"}
        },
        "required": ["id", "headline", "description"]
      }
    }
  },
  "required": ["items"]
}
```
