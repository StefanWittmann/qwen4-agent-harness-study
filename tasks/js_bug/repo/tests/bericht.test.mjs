import test from "node:test";
import assert from "node:assert/strict";
import { neuePosition } from "../src/position.mjs";
import { rechnungstext } from "../src/bericht.mjs";

test("Rechnungstext ohne Skonto", () => {
  const text = rechnungstext([neuePosition("A", 2, 5000, 1900)]);
  assert.equal(text, "19 %: netto 100,00 €, Steuer 19,00 €\nBrutto: 119,00 €\nZu zahlen: 119,00 €");
});
