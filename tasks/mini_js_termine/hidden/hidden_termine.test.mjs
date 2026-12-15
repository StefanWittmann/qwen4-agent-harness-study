import test from "node:test";
import assert from "node:assert/strict";
import { parseDatum, formatDatum, plusTage, wochentag } from "./src/datum.mjs";

test("plus Tage im Monat", () => assert.equal(plusTage("10.03.2026", 5), "15.03.2026"));
test("minus Tage im Monat", () => assert.equal(plusTage("20.06.2026", -10), "10.06.2026"));
test("Wochentag", () => assert.equal(wochentag("15.03.2026"), "Sonntag"));
test("Wochentag Neujahr", () => assert.equal(wochentag("01.01.2026"), "Donnerstag"));
test("Ende Februar plus 1", () => assert.equal(plusTage("28.02.2026", 1), "01.03.2026"));
test("Ende Januar plus 1", () => assert.equal(plusTage("31.01.2026", 1), "01.02.2026"));
test("Jahreswechsel", () => assert.equal(plusTage("31.12.2026", 1), "01.01.2027"));
test("parseDatum liefert den richtigen Monat", () => {
  assert.equal(parseDatum("15.03.2026").getMonth(), 2);
  assert.equal(formatDatum(new Date(2026, 2, 15)), "15.03.2026");
});
