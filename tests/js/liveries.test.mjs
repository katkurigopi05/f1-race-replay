import assert from "node:assert/strict";
import { test } from "node:test";

import { liveryFor } from "../../src/web/static/liveries.js";

test("paints a car in the colour from the timing data", () => {
  assert.equal(liveryFor({ team: "Ferrari", color: "#e8002d" }, 0).paint, "#e8002d");
  assert.equal(liveryFor({ team: "Ferrari" }, 0).paint, "#e10600");
});

test("gives each team its own second and third colour", () => {
  const schemes = ["Red Bull Racing", "Ferrari", "Mercedes", "McLaren", "Aston Martin"].map((team) => liveryFor({ team }, 0));
  assert.equal(new Set(schemes.map((s) => s.accent)).size, 5);
});

test("tells Racing Bulls, RB and Red Bull apart", () => {
  const racingBulls = liveryFor({ team: "Racing Bulls" }, 0);
  assert.deepEqual(liveryFor({ team: "RB" }, 0), racingBulls);
  assert.deepEqual(liveryFor({ team: "Visa Cash App RB" }, 0), racingBulls);
  assert.notDeepEqual(liveryFor({ team: "Red Bull Racing" }, 0), racingBulls);
  assert.notDeepEqual(liveryFor({ team: "Harbour" }, 0), racingBulls);
});

test("unknown and missing teams still get a full livery", () => {
  for (const driver of [{}, { team: null }, { team: "New Team", color: "#123456" }]) {
    const { paint, trim, accent, helmet } = liveryFor(driver, 3);
    assert.ok(paint && [trim, accent, helmet].every(Number.isInteger));
  }
});

test("team mates wear different helmets", () => {
  assert.notEqual(liveryFor({ team: "Ferrari" }, 4).helmet, liveryFor({ team: "Ferrari" }, 5).helmet);
});
