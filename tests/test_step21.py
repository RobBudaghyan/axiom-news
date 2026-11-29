"""Step 21: stabilize. The main key's state for the owner's alert, the Groq share for pass 1, the 3 h
expiry, and English and Russian as the only reader languages.

    venv/Scripts/python -m unittest tests.test_step21 -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from job import ai, translate  # noqa: E402
from job.config import Settings  # noqa: E402
from job.run import PlanList  # noqa: E402
from tests.helpers import Clock, FakeProvider, entry, grouping_responder, new_db  # noqa: E402
from tests.test_step20 import FEEDS, job_with, plan  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main_key(db):
    rows = db.query("SELECT value FROM meta WHERE key = 'main_key'")
    return json.loads(rows[0]["value"]) if rows else None


class MainKeyState(unittest.TestCase):
    def setUp(self):
        self.db = new_db()
        self.clock = Clock()
        FEEDS.entries = [entry("alpha", f"IRAN: item {i}", 10 + i, self.clock(), i) for i in range(3)]

    def run_with(self, key):
        job = job_with(self.db, [plan(FakeProvider("gemini", [grouping_responder({"IRAN": ["iran_war"]})]))], self.clock)
        self.assertIsInstance(job.plans, PlanList)
        job.plans.free_key = key
        job.run()

    def test_a_refused_key_is_written_for_the_alert(self):
        key = ai.KeyState("free")
        key.dead = "HTTP 402"
        self.run_with(key)
        self.assertEqual(main_key(self.db), {"dead": "HTTP 402", "at": int(self.clock())})

    def test_a_working_key_clears_it(self):
        self.run_with(ai.KeyState("free"))
        self.assertEqual(main_key(self.db)["dead"], None)

    def test_tests_without_a_key_state_write_nothing(self):
        self.run_with(None)
        self.assertIsNone(main_key(self.db))


class Settings21(unittest.TestCase):
    def test_groq_share_and_expiry(self):
        s = Settings()
        self.assertEqual(s.groq_max_chunks_per_run, 2)       # ~11k of Groq's ~25k tokens an hour; the editor keeps room
        self.assertEqual(s.pending_max_age_h, 3)


class TwoLanguages(unittest.TestCase):
    def test_only_english_and_russian(self):
        langs = json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))
        self.assertEqual((langs["enabled"], langs["available"]), (["en", "ru"], ["en", "ru"]))
        self.assertEqual(sorted(p.stem for p in (ROOT / "config" / "i18n").glob("*.json")), ["en", "ru"])
        self.assertEqual(set(translate.load_translate_prompt().notes), {"ru"})
        for g in translate.load_glossary() + translate.load_terms():
            self.assertFalse(g.keys() & {"hy", "fr", "hy_check", "fr_check"}, g["en"])


if __name__ == "__main__":
    unittest.main()
