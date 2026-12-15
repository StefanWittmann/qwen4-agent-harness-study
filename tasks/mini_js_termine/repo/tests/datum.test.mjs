import test from "node:test";
import assert from "node:assert/strict";
import { plusTage, wochentag } from "../src/datum.mjs";

test("plus Tage im Monat", () => assert.equal(plusTage("10.03.2026", 5), "15.03.2026"));

test("minus Tage im Monat", () => assert.equal(plusTage("20.06.2026", -10), "10.06.2026"));

test("Wochentag", () => assert.equal(wochentag("15.03.2026"), "Sonntag"));
