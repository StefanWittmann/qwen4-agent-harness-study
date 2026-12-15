import test from "node:test";
import assert from "node:assert/strict";
import { parseZeit, formatDauer } from "../src/zeit.mjs";

test("parseZeit", () => {
  assert.equal(parseZeit("06:30"), 390);
  assert.equal(parseZeit("0:00"), 0);
  assert.throws(() => parseZeit("24:00"));
});

test("formatDauer", () => {
  assert.equal(formatDauer(450), "7:30");
  assert.equal(formatDauer(0), "0:00");
});
