"""Step 22 Batch 2 (reliability) in the hourly job: each test fails without its fix.

H5 an unreadable 200 answer is a bad answer, not a crash; H6 D1 never retries a write that may
already have run; M1 the editor keeps to a plan's max_chunks (the paid key: 2 calls a run); M4 the
job never exits with no message; M5 fallbacks say why, and our own bugs are not taken for bad
answers; M6 every Groq request is logged.
"""
from __future__ import annotations

import io
import json
import re
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from job import ai, chain, custom, editor  # noqa: E402
from job import run as run_mod  # noqa: E402
from job.config import Settings  # noqa: E402
from job.d1 import D1, D1Error, repeatable  # noqa: E402
from job.run import ProviderPlan  # noqa: E402
from tests.helpers import T0, TOPICS, FakeProvider, FakeResponse, FakeSession, new_db  # noqa: E402
from tests.test_step20 import EM, GROQ_OK, job_with, plan  # noqa: E402


class NotJson(FakeResponse):
    def __init__(self):
        super().__init__(200, {})
        self.text = "<html>Bad gateway</html>"

    def json(self):
        raise ValueError("Expecting value")


class H5UnreadableAnswer(unittest.TestCase):
    def test_gemini_200_with_a_body_that_is_not_json_is_an_invalid_answer(self):
        g = ai.GeminiProvider("k", "m", session=FakeSession([NotJson()]), retry_delays=())
        with self.assertRaises(ai.AIError) as cm:
            g.generate("p", None)
        self.assertEqual(cm.exception.kind, "invalid")

    def test_groq_200_with_a_body_that_is_not_json_moves_the_pool_to_the_next_model(self):
        a = ai.GroqProvider("k", "a", session=FakeSession([NotJson()]), sleep=lambda s: None)
        b = ai.GroqProvider("k", "b", session=FakeSession([FakeResponse(200, GROQ_OK)]), sleep=lambda s: None)
        pool = chain.GroqPool([a, b], sleep=lambda s: None)
        self.assertEqual(pool.generate("p", None).model, "b")


class Flaky:
    """A session whose first POST fails the given way; then every POST succeeds."""

    def __init__(self, first):
        self.first, self.posts, self.headers = first, 0, {}

    def post(self, url, json=None, timeout=None):
        self.posts += 1
        if self.posts == 1:
            if isinstance(self.first, Exception):
                raise self.first
            return self.first
        n = len(json["batch"]) if "batch" in json else 1
        return FakeResponse(200, {"success": True, "result": [{"results": [{"id": 1}], "meta": {}}] * n})


class H6NoBlindRetry(unittest.TestCase):
    def db(self, first):
        s = Flaky(first)
        return D1("a", "d", "t", session=s, sleep=lambda _s: None), s

    def test_a_new_story_insert_is_not_retried_after_a_timeout(self):
        d1, s = self.db(requests.ReadTimeout("read timed out"))
        with self.assertRaises(D1Error):
            d1.batch([("INSERT INTO stories (summary) VALUES (?) RETURNING id", ["x"])])
        self.assertEqual(s.posts, 1, "never sent twice: the first one may have been written")

    def test_an_increment_is_not_retried_after_a_5xx(self):
        d1, s = self.db(FakeResponse(503, {}))
        with self.assertRaises(D1Error):
            d1.batch([("UPDATE stories SET source_count=source_count+? WHERE id=?", [1, 2])])
        self.assertEqual(s.posts, 1)

    def test_repeatable_statements_and_429s_are_still_retried(self):
        d1, s = self.db(requests.ReadTimeout("read timed out"))
        self.assertEqual(d1.query("SELECT id FROM stories"), [{"id": 1}])
        self.assertEqual(s.posts, 2)
        d1, s = self.db(FakeResponse(429, {}))   # refused, so it surely did not run
        d1.batch([("INSERT INTO stories (summary) VALUES (?) RETURNING id", ["x"])])
        self.assertEqual(s.posts, 2)
        d1, s = self.db(FakeResponse(503, {}))
        d1.batch([("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", ["k", "v"])])
        self.assertEqual(s.posts, 2)

    def test_repeatable(self):
        self.assertFalse(repeatable("INSERT INTO ai_calls (at) VALUES (?)"))
        self.assertFalse(repeatable("UPDATE x SET n = n + 1"))
        self.assertTrue(repeatable("INSERT INTO items_seen (url_hash) VALUES (?) ON CONFLICT DO NOTHING"))
        self.assertTrue(repeatable("UPDATE items SET status='done', story_id=? WHERE id IN (?)"))


def unscored_pool(db, n):
    for i in range(n):
        db.query("INSERT INTO stories (summary, topics, importance, best_url, best_source, best_tier, created_at, updated_at) "
                 "VALUES (?, ?, 6, 'u', 'A', 1, ?, ?)",
                 [f"story {i} about things", json.dumps(["politics_conflicts"]), int(T0) - 60, int(T0) - 60])


def scores_everything(prompt: str) -> dict:
    ids = re.findall(r"^S(\d+) \|", prompt, re.M)
    return {"events": [{"ids": [f"S{i}"], "score": 5, "topic": "politics_conflicts", "topic_score": 5,
                        "headline": "", "description": "", "emojis": ""} for i in ids]}


class M1EditorKeepsMaxChunks(unittest.TestCase):
    def test_the_paid_plan_answers_at_most_its_max_chunks_editor_calls(self):
        db = new_db()
        unscored_pool(db, 70)          # 20 a paid call: 4 calls would be needed
        paid = FakeProvider("gemini_paid", [scores_everything] * 4)
        ed = editor.Editor(db, [ProviderPlan(paid, 25000, 0, 2, paid=True)], topics=TOPICS, facts=[],
                           facts_checked="2026-01-01", log=lambda _m: None)
        res = ed.run(int(T0))
        self.assertEqual(len(paid.prompts), 2)
        self.assertEqual(res.status, "ok")

    def test_a_free_model_with_room_still_takes_every_round(self):
        db = new_db()
        unscored_pool(db, 70)
        free = FakeProvider("gemini", [scores_everything] * 4)
        s = Settings(editor_new=20)
        ed = editor.Editor(db, [ProviderPlan(free, 25000, 0, 4)], topics=TOPICS, facts=[], facts_checked="x",
                           settings=s, log=lambda _m: None)
        ed.run(int(T0))
        self.assertEqual(len(free.prompts), 4)


class M4NeverSilent(unittest.TestCase):
    def test_a_failure_before_the_run_starts_prints_a_traceback(self):
        class Broken:
            def __init__(self, *a, **k):
                raise KeyError("topics.yaml has no 'topics'")
        err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")   # main() reconfigures the stream
        with mock.patch.object(run_mod, "load_env", lambda: {}), \
                mock.patch.object(run_mod, "build_from_env", lambda env, s: (None, [])), \
                mock.patch.object(run_mod, "recent_run_started", lambda *a: None), \
                mock.patch.object(run_mod, "Job", Broken), redirect_stderr(err):
            code = run_mod.main([])
        err.flush()
        text = err.buffer.getvalue().decode("utf-8")
        self.assertEqual(code, 1)
        self.assertIn("Traceback", text)
        self.assertIn("topics.yaml has no 'topics'", text)


class M5SayWhy(unittest.TestCase):
    def test_an_unreadable_spend_ledger_says_why(self):
        class Down:
            def query(self, *a):
                raise RuntimeError("D1 HTTP 500: overloaded")
        g = chain.SpendGuard.load(Down(), EM, int(T0))
        self.assertIn("D1 HTTP 500: overloaded", g.why_not(0.0))

    def test_the_followed_topics_fallback_is_logged(self):
        logs = []
        job = job_with(new_db(), [plan(FakeProvider("gemini", []))], lambda: T0)
        job.log = logs.append
        job.db = mock.Mock(query=mock.Mock(side_effect=RuntimeError("no such table: users")))
        job.custom_topics = []
        self.assertTrue(set(job.main_order) <= job.followed_topics())
        self.assertTrue(any("no such table: users" in m for m in logs))

    def test_a_bug_in_the_keyword_code_raises_instead_of_calling_the_next_provider(self):
        db = new_db()
        db.query("INSERT INTO custom_topics (id, tag, names, emoji, definition, queries, boost_max, created_at) "
                 "VALUES (1, 'c1', ?, '🇯🇵', 'Japan', '[]', 1, 1)", [json.dumps({"en": "Japan", "ru": "Япония"})])
        ok = {"keywords": {"en": ["Japan", "Tokyo"], "ru": ["Япония"]}}
        first, second = FakeProvider("gemini", [ok]), FakeProvider("gemini", [ok])
        plans = [ProviderPlan(first, 25000, 0, 4), ProviderPlan(second, 25000, 0, 4)]
        with mock.patch.object(custom, "clean_keywords", side_effect=TypeError("a bug")):
            with self.assertRaises(TypeError):
                custom.backfill_keywords(db, plans, now=int(T0))
        self.assertEqual(second.prompts, [], "the next provider is not asked because of our own bug")

    def test_a_bad_keyword_answer_still_moves_on(self):
        db = new_db()
        db.query("INSERT INTO custom_topics (id, tag, names, emoji, definition, queries, boost_max, created_at) "
                 "VALUES (1, 'c1', ?, '🇯🇵', 'Japan', '[]', 1, 1)", [json.dumps({"en": "Japan", "ru": "Япония"})])
        first = FakeProvider("gemini", ["[1, 2]"])
        second = FakeProvider("gemini", [{"keywords": {"en": ["Japan", "Tokyo", "Osaka"], "ru": ["Япония"]}}])
        done = custom.backfill_keywords(db, [ProviderPlan(first, 25000, 0, 4), ProviderPlan(second, 25000, 0, 4)], now=int(T0))
        self.assertEqual(done, ["c1"])


class M6EveryGroqRequestLogged(unittest.TestCase):
    def pool(self, *members):
        return chain.GroqPool([ai.GroqProvider("k", m, session=FakeSession(r), sleep=lambda s: None) for m, r in members],
                              sleep=lambda s: None)

    def test_a_429_then_an_answer_is_two_rows(self):
        pool = self.pool(("a", [FakeResponse(429, {"error": {"message": "TPM"}}, {"retry-after": "7"})]),
                         ("b", [FakeResponse(200, GROQ_OK)]))
        job = job_with(new_db(), [plan(pool)], lambda: T0)
        res = pool.generate("p", None)
        job._log_call(pool, True, 3, res, None)
        self.assertEqual([(c[2], c[3], c[10]) for c in job.calls_log], [("a", 0, 429), ("b", 1, None)])

    def test_every_model_failing_is_one_row_per_request(self):
        pool = self.pool(("a", [FakeResponse(503, {"error": {"message": "busy"}})]),
                         ("b", [FakeResponse(503, {"error": {"message": "busy"}})]))
        job = job_with(new_db(), [plan(pool)], lambda: T0)
        with self.assertRaises(ai.AIError) as cm:
            pool.generate("p", None)
        job._log_call(pool, False, 3, None, str(cm.exception))
        self.assertEqual([(c[2], c[3]) for c in job.calls_log], [("a", 0), ("b", 0)])


if __name__ == "__main__":
    unittest.main()
