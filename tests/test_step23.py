"""Step 23: free Flash-Lite translates Russian when Gemini 4 Hydrogen's free 20 requests a day are used.

The audit (reports/step-23-audit.md) found Russian made in only 38 of 96 runs: the two strong free
models allow 20 requests a day each and the paid key stops at about $0.066 a day. The chain is now
Hydrogen, 3.1 Flash-Lite, 3.5 Flash-Lite, then the paid key (config/ai_budget.json `translate_free`).
These tests build the chain from that config, so each fails on the old one (Hydrogen, 3.8 Flash):

- the order of the translation chain, never Groq, 3.8 Flash out
- the budget guard counts the Flash-Lite translation calls (they are guarded models)
- a Hydrogen quota 429 hands the batch to 3.1 Flash-Lite, the meaning check runs there, no paid call
- the code checks still reject a Flash-Lite answer ("в Украине", a wrong number)
- the meaning check still redoes a drifted Flash-Lite translation

    venv/Scripts/python -m unittest tests.test_step23 -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from job import ai, chain, translate  # noqa: E402
from job.config import Settings  # noqa: E402
from job.run import ProviderPlan  # noqa: E402
from tests.helpers import T0, FakeProvider, new_db  # noqa: E402
from tests.test_step20 import RU_BAD, RU_EN, RU_GOOD, check_answer, ru_reply  # noqa: E402
from tests.test_translate import LANGS, add_story, add_user, rows  # noqa: E402

BUDGET = json.loads((Path(__file__).resolve().parent.parent / "config" / "ai_budget.json").read_text(encoding="utf-8"))
FREE = BUDGET["chain"]["translate_free"]
QUOTA = ai.AIError("gemini", "HTTP 429: You exceeded your current quota "
                   "[quota: GenerateRequestsPerDayPerProjectPerModel-FreeTier=20]", kind="rate_limit", status=429)


def model(name: str, responses: list) -> FakeProvider:
    p = FakeProvider("gemini", responses)
    p.model = name
    return p


def chain_of(free: dict[str, list], paid_calls: list | None = None):
    """The translation chain in the config's order: a fake free model per `translate_free` entry (its
    responses from `free`, none = any call fails the test), then one paid plan that must not be called."""
    plans = [ProviderPlan(model(m, free.get(m, [])), 25000, 0, 1, label=m) for m in FREE]
    paid = FakeProvider("gemini_paid", paid_calls or [])
    plans.append(ProviderPlan(paid, 25000, 0, 1, label="emergency:gemini-3-flash-preview", paid=True))
    return plans, paid


def translator(db, plans):
    calls = []
    tr = translate.Translator(db, plans, settings=Settings(), languages=LANGS, glossary=[],
                              on_call=lambda p, ok, n, res, err, kind: calls.append((p.model, ok, kind)),
                              log=lambda _m: None, terms=translate.load_terms())
    return tr, calls


class TheChain(unittest.TestCase):
    def test_hydrogen_then_flash_lite_then_paid_never_groq(self):
        import job.run as run
        env = {"GEMINI_API_KEY": "f", "GROQ_API_KEY": "g", "GEMINI_EMERGENCY_API_KEY": "p", "CLOUDFLARE_ACCOUNT_ID": "a",
               "D1_DATABASE_ID": "d", "CLOUDFLARE_D1_TOKEN": "t"}
        with mock.patch.object(run, "D1"), mock.patch.object(chain.SpendGuard, "load", lambda db, cfg, now: chain.SpendGuard(cfg)):
            _, plans = run.build_from_env(env, Settings(), BUDGET)
        self.assertEqual([p.label for p in plans.translate],
                         ["gemini-4-hydrogen", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite",
                          "emergency:gemini-3-flash-preview", "emergency:gemini-3.8-flash"])
        self.assertEqual([p.provider.model for p in plans.translate[:3]],
                         ["gemini-4-hydrogen", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite"])
        self.assertFalse(any(p.provider.name == "groq" or p.small for p in plans.translate))
        self.assertEqual([p.paid for p in plans.translate], [False, False, False, True, True])

    def test_the_guard_counts_the_flash_lite_translations(self):
        # level 2 of the guard (job/guard.py) holds translations when the guarded models are spent
        self.assertTrue(set(FREE[1:]) <= set(BUDGET["gemini_models"]))
        self.assertTrue(all(BUDGET["soft_limits"].get(m) for m in FREE[1:]))


class FlashLiteTakesOver(unittest.TestCase):
    def setUp(self):
        self.db = new_db()
        add_user(self.db, 1, "ru")

    def test_a_hydrogen_quota_429_hands_the_batch_to_3_1_flash_lite_with_its_meaning_check(self):
        sid = add_story(self.db, RU_EN, description="")
        plans, paid = chain_of({"gemini-4-hydrogen": [QUOTA],
                                "gemini-3.1-flash-lite": [ru_reply(RU_GOOD), check_answer({})]})
        tr, calls = translator(self.db, plans)
        res = tr.run(T0)
        r = rows(self.db, "ru")[sid]
        self.assertEqual((r["ok"], r["headline"], r["provider"]), (1, RU_GOOD, "gemini-3.1-flash-lite"))
        self.assertEqual(calls, [("gemini-4-hydrogen", False, "translate_ru"),
                                 ("gemini-3.1-flash-lite", True, "translate_ru"),
                                 ("gemini-3.1-flash-lite", True, "backcheck_ru")])
        self.assertEqual((paid.prompts, res.langs["ru"].unanswered, res.status), ([], 0, "ok"))

    def test_3_5_flash_lite_when_3_1_is_also_out(self):
        sid = add_story(self.db, RU_EN, description="")
        plans, paid = chain_of({"gemini-4-hydrogen": [QUOTA], "gemini-3.1-flash-lite": [QUOTA],
                                "gemini-3.5-flash-lite": [ru_reply(RU_GOOD), check_answer({})]})
        tr, _ = translator(self.db, plans)
        tr.run(T0)
        self.assertEqual(rows(self.db, "ru")[sid]["provider"], "gemini-3.5-flash-lite")
        self.assertEqual(paid.prompts, [])

    def test_the_code_checks_still_reject_a_flash_lite_answer(self):
        a = add_story(self.db, "Russian strike in Ukraine kills 12 people", description="")
        b = add_story(self.db, "Armenia sends 40 rescuers to Turkey", description="")
        bad = {a: "Российский удар в Украине убил 12 человек", b: "Армения направила 14 спасателей в Турцию"}

        def reply(prompt):
            items = json.loads(prompt.split("STORIES (JSON):\n", 1)[1].split("\n\nAnswer with JSON", 1)[0])
            return {"items": [{"id": s["id"], "headline": bad[int(s["id"][1:])], "description": ""} for s in items]}

        # both rejected: the whole answer is asked once more, then the rows say why; no meaning check
        plans, paid = chain_of({"gemini-4-hydrogen": [QUOTA], "gemini-3.1-flash-lite": [reply, reply]})
        tr, _ = translator(self.db, plans)
        res = tr.run(T0)
        got = rows(self.db, "ru")
        self.assertEqual((got[a]["ok"], got[b]["ok"]), (0, 0))
        self.assertIn("на Украине", got[a]["note"])
        self.assertIn("40", got[b]["note"])
        self.assertEqual((res.langs["ru"].rejected, paid.prompts), (2, []))

    def test_the_meaning_check_still_redoes_a_drifted_flash_lite_translation(self):
        sid = add_story(self.db, RU_EN, description="")
        back = {RU_BAD: "Ukrainian deception says Russian special services posted 20 million fortune-telling job ads on Discord",
                RU_GOOD: RU_EN}
        plans, paid = chain_of({"gemini-4-hydrogen": [QUOTA],
                                "gemini-3.1-flash-lite": [ru_reply(RU_BAD), check_answer(back),
                                                          ru_reply(RU_GOOD), check_answer(back)]})
        tr, calls = translator(self.db, plans)
        res = tr.run(T0)
        r = rows(self.db, "ru")[sid]
        self.assertEqual((r["ok"], r["headline"], r["provider"]), (1, RU_GOOD, "gemini-3.1-flash-lite"))
        self.assertEqual((res.langs["ru"].drifted, res.langs["ru"].redone), (1, 1))
        self.assertEqual(paid.prompts, [])


if __name__ == "__main__":
    unittest.main()
