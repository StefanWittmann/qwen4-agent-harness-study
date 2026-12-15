import test from "node:test";
import assert from "node:assert/strict";
import { median, zusammenfassung } from "../src/statistik.mjs";

test("Median ungerade", () => assert.equal(median([1, 2, 3]), 2));

test("Median gerade", () => assert.equal(median([1, 2, 3, 4]), 2.5));

test("Zusammenfassung", () => {
  assert.deepEqual(zusammenfassung([30, 10, 20]), { median: 20, erster: 30, letzter: 20, anzahl: 3 });
});
