// Step 22 Batch 2 (reliability): Telegram calls cannot hang, and what counts as a failure worth
// trying again. (H1 is in staging.test.mjs, H3 in welcome.test.mjs.)
import { test, describe, afterEach } from "node:test";
import assert from "node:assert/strict";
import { TG_TIMEOUT_MS, sendPlain, temporaryFailure } from "../src/telegram.js";

const realFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = realFetch; });

describe("Step 22 (H4): Telegram calls have a timeout", () => {
  test("every Telegram request carries an abort signal with the timeout", async () => {
    let init;
    globalThis.fetch = async (url, i) => { init = i; return new Response(JSON.stringify({ ok: true, result: {} }), { status: 200 }); };
    await sendPlain("TOKEN", 1, "hi");
    assert.ok(init.signal instanceof AbortSignal, "a signal is passed");
    assert.equal(init.signal.aborted, false);
    assert.ok(TG_TIMEOUT_MS > 0 && TG_TIMEOUT_MS <= 10000);
  });

  test("a call that hangs is given up when its signal fires, with no HTTP status (a temporary failure)", async () => {
    globalThis.fetch = (url, i) => new Promise((_, reject) => {
      i.signal.addEventListener("abort", () => reject(Object.assign(new Error("The operation was aborted due to timeout"), { name: "TimeoutError" })));
      // simulate the timeout firing now instead of waiting 8 seconds
      i.signal.dispatchEvent(new Event("abort"));
    });
    const err = await sendPlain("TOKEN", 1, "hi").catch((e) => e);
    assert.equal(err.name, "TimeoutError");
    assert.equal(temporaryFailure(err), true);
  });

  test("temporaryFailure: 429, 5xx and no status are temporary; 403 and other 4xx are final", () => {
    for (const status of [429, 500, 502, undefined]) assert.equal(temporaryFailure({ status }), true, String(status));
    for (const status of [400, 403, 404]) assert.equal(temporaryFailure({ status }), false, String(status));
  });
});
