import test from "node:test";
import assert from "node:assert/strict";
import { neuePosition } from "../src/position.mjs";
import { rechnungssumme, steuerJeSatz } from "../src/rechnung.mjs";

test("Summe mit glatten Beträgen", () => {
  const s = rechnungssumme([neuePosition("A", 2, 5000, 1900)]);
  assert.deepEqual(s, { netto: 10000, steuer: 1900, brutto: 11900, skonto: 0, zuZahlen: 11900 });
});

test("zwei Steuersätze, sortiert", () => {
  const g = steuerJeSatz([neuePosition("A", 1, 10000, 1900), neuePosition("B", 1, 10000, 700)]);
  assert.deepEqual(g.map((x) => x.satz), [700, 1900]);
  assert.deepEqual(g.map((x) => x.steuer), [700, 1900]);
});

test("Skonto vom Brutto", () => {
  const s = rechnungssumme([neuePosition("A", 1, 10000, 1900)], { skonto: 200 });
  assert.equal(s.skonto, 238);
  assert.equal(s.zuZahlen, 11662);
});

test("Steuer wird kaufmännisch gerundet", () => {
  const s = rechnungssumme([neuePosition("A", 1, 1250, 1900)]);
  assert.equal(s.steuer, 238);
  assert.equal(s.brutto, 1488);
});
