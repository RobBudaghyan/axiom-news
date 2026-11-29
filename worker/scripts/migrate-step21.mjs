// Step 21 (owner), run once BEFORE deploying the Step 21 Worker: French and Armenian are no longer
// reader languages, and the daily stats count late digests.
//   - users.lang fr or hy -> en (the owner chose English for the only such reader, himself);
//   - story_translations and digest_holds rows in fr or hy are deleted (nothing reads them any more);
//   - daily_stats gets the column digests_late (Admin's daily health line). RUN THIS BEFORE deploying the
//     Step 21 Worker: its digest tick writes that column.
// Then run setup-bot.mjs, which clears the bot's French and Armenian commands and descriptions and
// gives every chat with its own command list the list of its new language.
// Safe to run again: nothing left to change the second time. Uses the live D1 (REST, credentials from
// ../.env, ../.env.staging on top with AXIOM_ENV=staging). Prints counts; never prints secrets.
//
//   AXIOM_ENV=staging node scripts/migrate-step21.mjs --dry    show what would change on staging
//   AXIOM_ENV=staging node scripts/migrate-step21.mjs          change staging
//   node scripts/migrate-step21.mjs                            production, after "ship it"
import { pathToFileURL } from "node:url";

export const REMOVED = ["fr", "hy"];
export const TO = "en";
export const LATE_COLUMN_SQL = "ALTER TABLE daily_stats ADD COLUMN digests_late INTEGER NOT NULL DEFAULT 0";

export function statements() {
  const qs = REMOVED.map((_, i) => `?${i + 1}`).join(",");
  return [
    { sql: `UPDATE users SET lang = ?${REMOVED.length + 1} WHERE lang IN (${qs})`, params: [...REMOVED, TO] },
    { sql: `DELETE FROM story_translations WHERE lang IN (${qs})`, params: REMOVED },
    { sql: `DELETE FROM digest_holds WHERE lang IN (${qs})`, params: REMOVED },
  ];
}

async function main() {
  const { d1Rest, loadEnv, STAGING } = await import("./digest-cli.mjs");
  const dry = process.argv.includes("--dry");
  const db = d1Rest(loadEnv());
  console.log(`database: ${STAGING ? "STAGING" : "PRODUCTION"}`);
  const qs = REMOVED.map((_, i) => `?${i + 1}`).join(",");
  const count = async () => ({
    users: (await db.query(`SELECT lang, language AS telegram, count(*) AS n FROM users WHERE lang IN (${qs}) GROUP BY lang, language`, REMOVED)),
    translations: (await db.query(`SELECT count(*) AS n FROM story_translations WHERE lang IN (${qs})`, REMOVED))[0]?.n ?? 0,
    holds: (await db.query(`SELECT count(*) AS n FROM digest_holds WHERE lang IN (${qs})`, REMOVED))[0]?.n ?? 0,
  });
  const cols = (await db.query("PRAGMA table_info(daily_stats)")).map((c) => c.name);
  const needColumn = !cols.includes("digests_late");
  console.log(`daily_stats.digests_late: ${needColumn ? "to add" : "already there"}`);
  const before = await count();
  console.log(`users to move to ${TO}: ${JSON.stringify(before.users)}; translations to delete: ${before.translations}; holds: ${before.holds}`);
  if (dry) {
    console.log("[dry run: nothing written]");
    return;
  }
  if (needColumn) await db.query(LATE_COLUMN_SQL);
  await db.batch(statements());
  const after = await count();
  console.log(`[written; left: users ${after.users.length}, translations ${after.translations}, holds ${after.holds}]`);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main();
