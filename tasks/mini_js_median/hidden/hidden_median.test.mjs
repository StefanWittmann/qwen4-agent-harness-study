import test from "node:test";
import assert from "node:assert/strict";
import { median, zusammenfassung } from "./src/statistik.mjs";

test("Median ungerade", () => assert.equal(median([1, 2, 3]), 2));
test("Median gerade", () => assert.equal(median([1, 2, 3, 4]), 2.5));
test("Median unsortiert zweistellig", () => assert.equal(median([10, 9, 100, 2]), 9.5));
test("Zusammenfassung", () => {
  assert.deepEqual(zusammenfassung([30, 10, 20]), { median: 20, erster: 30, letzter: 20, anzahl: 3 });
});
test("Median lässt das Array unverändert", () => {
  const reihe = [30, 10, 20];
  assert.equal(median(reihe), 20);
  assert.deepEqual(reihe, [30, 10, 20]);
});
test("Zusammenfassung lässt das Array unverändert", () => {
  const reihe = [5, 1, 4, 2];
  zusammenfassung(reihe);
  assert.deepEqual(reihe, [5, 1, 4, 2]);
});
