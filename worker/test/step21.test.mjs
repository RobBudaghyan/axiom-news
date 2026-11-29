// Step 21: stabilize. The main key alert, the paid-spend alert only near the cap, late digests counted,
// one health line a day in Admin, and English and Russian as the only reader languages.
import { test, describe } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { MAIN_KEY_FRESH_S, watchCandidates } from "../src/watch.js";
import { DIGEST_LATE_S, runTick } from "../src/cron.js";
import { HEALTH_DAYS, adminStatements, adminSummary, healthDays, shapeAdmin } from "../src/admin.js";
import { DICTS, LANGS } from "../src/i18n.js";
import { NAME_LANGS } from "../src/custom.js";
import { REMOVED, statements as migrateStatements } from "../scripts/migrate-step21.mjs";
import { addStory, addUser, fakeD1 } from "./helpers.mjs";

const NOW = Math.floor(Date.parse("2026-11-29T10:30:00Z") / 1000);
const meta = (o) => Object.entries(o).map(([key, v]) => ({ key, value: JSON.stringify(v) }));

describe("Step 21: the main key alert", () => {
  test("a refused main key alerts with what to do; a working or stale state does not", () => {
    const c = watchCandidates([meta({ main_key: { dead: "HTTP 402", at: NOW - 600 } }), []], NOW);
    assert.deepEqual(c.map((x) => x.kind), ["main_key"]);
    assert.match(c[0].text, /main Gemini key is refused \(HTTP 402\)/);
    assert.match(c[0].text, /\nWhat to do: make a new key in AI Studio in a project with NO billing/);
    assert.doesNotMatch(c[0].text, /[–—]/);
    assert.deepEqual(watchCandidates([meta({ main_key: { dead: null, at: NOW - 600 } }), []], NOW), []);
    assert.deepEqual(watchCandidates([meta({ main_key: { dead: "HTTP 402", at: NOW - MAIN_KEY_FRESH_S - 1 } }), []], NOW), [],
      "an old state (the job stopped writing) is not a fresh refusal");
  });

  test("the hourly tick sends it once a day, on production only", async () => {
    const { db, sqlite } = fakeD1();
    sqlite.prepare("INSERT INTO meta (key, value) VALUES ('main_key', ?)").run(JSON.stringify({ dead: "HTTP 402", at: NOW - 600 }));
    const sent = [];
    const io = { send: async () => ({}), alert: async (t) => sent.push(t), appUrl: "https://w.test/app/" };
    const hour = NOW - (NOW % 3600) + 7 * 60;
    await runTick(db, io, hour, { digests: false, guard: true, stats: false, health: true });
    await runTick(db, io, hour + 3600, { digests: false, guard: true, stats: false, health: true });
    assert.equal(sent.filter((t) => /main Gemini key is refused/.test(t)).length, 1);
    const quiet = fakeD1();
    quiet.sqlite.prepare("INSERT INTO meta (key, value) VALUES ('main_key', ?)").run(JSON.stringify({ dead: "HTTP 402", at: NOW - 600 }));
    const none = [];
    await runTick(quiet.db, { ...io, alert: async (t) => none.push(t) }, hour, { digests: false, guard: true, stats: false, health: false });
    assert.equal(none.length, 0, "staging never alerts");
  });

  test("Admin's health line turns red with the reason", async () => {
    const { db, sqlite } = fakeD1();
    sqlite.prepare("INSERT INTO meta (key, value) VALUES ('main_key', ?)").run(JSON.stringify({ dead: "HTTP 402", at: NOW - 600 }));
    sqlite.prepare("INSERT INTO job_runs (started_at, finished_at, status, provider) VALUES (?, ?, 'ok', 'groq')").run(NOW - 1400, NOW - 1300);
    const A = shapeAdmin(await db.batch(adminStatements(NOW)), NOW);
    assert.deepEqual(A.health.main_key, { dead: "HTTP 402", at: NOW - 600 });
    const S = adminSummary({ ...A, custom: { guard: { level: 0, job_level: 0, models: [] } } }, NOW);
    assert.equal(S.level, "bad");
    assert.match(S.reason, /main Gemini key is refused \(HTTP 402\)/);
  });
});

describe("Step 21: one health line a day", () => {
  test("runs on time, digests on time, held, paid; today counts only the :07 starts already passed", () => {
    const rows = [
      [{ day: "2026-11-29", runs: 11, on_time: 10, full: 9 }, { day: "2026-11-28", runs: 24, on_time: 24, full: 24 }],
      [{ day: "2026-11-29", sent: 6, failed: 0, late: 1 }, { day: "2026-11-28", sent: 14, failed: 0, late: 0 }],
      [{ day: "2026-11-29", n: 2 }],
      [{ day: "2026-11-29", n: 3 }],
      [{ day: "2026-11-29", usd: 0.0123 }],
    ];
    const d = healthDays(rows, NOW);
    assert.equal(d.length, HEALTH_DAYS);
    assert.deepEqual(d.map((x) => x.day).slice(0, 3), ["2026-11-29", "2026-11-28", "2026-11-27"]);
    assert.equal(d[0].expected_runs, 11);                   // 00:07 to 10:07 UTC
    assert.equal(d[0].line, "Runs 10/11 on time (9 full) · Digests 5/6 on time · Held 3 (2 in English) · Paid $0.01");
    assert.equal(d[0].level, "warn");
    assert.equal(d[1].line, "Runs 24/24 on time (24 full) · Digests 14/14 on time · Held 0 · Paid $0.00");
    assert.equal(d[1].level, "ok");
    assert.equal(d[2].level, "bad", "a day with no runs at all");
    for (const x of d) assert.doesNotMatch(x.line, /[–—]/);
  });

  test("from the real tables: a run at :07 is on time, one at :43 is not; Admin carries the rows", async () => {
    const { db, sqlite } = fakeD1();
    const h0 = NOW - (NOW % 3600);
    const run = sqlite.prepare("INSERT INTO job_runs (started_at, finished_at, status) VALUES (?, ?, ?)");
    run.run(h0 + 7 * 60 + 20, h0 + 10 * 60, "ok");
    run.run(h0 - 3600 + 43 * 60, h0 - 3600 + 45 * 60, "partial");
    sqlite.prepare("INSERT INTO daily_stats (day, digests_sent, digests_late) VALUES ('2026-11-29', 4, 1)").run();
    sqlite.prepare("INSERT INTO ai_spend (at, source, model, usd) VALUES (?, 'job', 'm', 0.02)").run(NOW - 60);
    const A = shapeAdmin(await db.batch(adminStatements(NOW)), NOW);
    assert.deepEqual([A.days[0].runs, A.days[0].runs_on_time, A.days[0].runs_full], [2, 1, 1]);
    assert.deepEqual([A.days[0].digests, A.days[0].digests_late, A.days[0].paid], [4, 1, 0.02]);
  });

  test("the digest tick counts a digest sent more than 10 minutes after its slot as late", async () => {
    const { db, sqlite } = fakeD1();
    const slot = NOW - (NOW % 3600);
    addUser(sqlite, { id: 5, next_digest_at: slot - DIGEST_LATE_S - 60, digest_times: '["14:00"]' });
    addUser(sqlite, { id: 6, next_digest_at: slot, digest_times: '["14:00"]' });
    addStory(sqlite, "Big news", ["politics_conflicts"], 8, NOW - 600);
    const io = { send: async () => ({ message_id: 1 }), alert: async () => {}, appUrl: "https://w.test/app/" };
    const out = await runTick(db, io, slot + 30, { digests: true, guard: false, stats: false, health: false });
    assert.equal(out.sent, 2);
    const row = sqlite.prepare("SELECT digests_sent, digests_late FROM daily_stats").get();
    assert.deepEqual({ ...row }, { digests_sent: 2, digests_late: 1 });
  });

  test("the Mini App shows the lines in Admin", () => {
    const js = readFileSync(new URL("../public/app/app.js", import.meta.url), "utf8");
    assert.match(js, /section\("Last 7 days \(UTC\)", A\.days\.map/);
  });
});

describe("Step 21: English and Russian only", () => {
  test("the dictionaries, the picker and custom topic names", () => {
    assert.deepEqual(LANGS.enabled, ["en", "ru"]);
    assert.deepEqual(Object.keys(DICTS), ["en", "ru"]);
    assert.deepEqual(NAME_LANGS, ["en", "ru"]);
    const i18n = readFileSync(new URL("../public/app/i18n.js", import.meta.url), "utf8");
    assert.doesNotMatch(i18n, /"fr"|"hy"|Français|Հայերեն/);
  });

  test("the migration moves fr and hy readers to English and drops their translations and holds", async () => {
    const { db, sqlite } = fakeD1();
    addUser(sqlite, { id: 1, lang: "hy" });
    addUser(sqlite, { id: 2, lang: "fr" });
    addUser(sqlite, { id: 3, lang: "ru" });
    const sid = addStory(sqlite, "A story", ["armenia"], 7, NOW - 600);
    for (const lang of ["ru", "hy", "fr"]) {
      sqlite.prepare("INSERT INTO story_translations (story_id, lang, ok, headline, src, created_at) VALUES (?, ?, 1, 'x', 'x', ?)").run(sid, lang, NOW);
    }
    sqlite.prepare("INSERT INTO digest_holds (user_id, story_id, lang, at) VALUES (1, ?, 'hy', ?)").run(sid, NOW);
    assert.deepEqual(REMOVED, ["fr", "hy"]);
    await db.batch(migrateStatements());
    assert.deepEqual(sqlite.prepare("SELECT id, lang FROM users ORDER BY id").all().map((r) => [r.id, r.lang]), [[1, "en"], [2, "en"], [3, "ru"]]);
    assert.deepEqual(sqlite.prepare("SELECT lang FROM story_translations").all().map((r) => r.lang), ["ru"]);
    assert.equal(sqlite.prepare("SELECT count(*) AS n FROM digest_holds").get().n, 0);
  });
});
