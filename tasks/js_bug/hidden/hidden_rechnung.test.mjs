import test from "node:test";
import assert from "node:assert/strict";
import { parseBetrag, formatBetrag, prozentVon } from "./src/geld.mjs";
import { neuePosition, mengenrabatt, nettobetrag } from "./src/position.mjs";
import { rechnungssumme, steuerJeSatz } from "./src/rechnung.mjs";
import { rechnungstext } from "./src/bericht.mjs";

test("parseBetrag", () => {
  assert.equal(parseBetrag("1.234,56"), 123456);
  assert.equal(parseBetrag("-5,5"), -550);
});
test("formatBetrag", () => {
  assert.equal(formatBetrag(-500), "-5,00 €");
  assert.equal(formatBetrag(123456), "1.234,56 €");
});
test("prozentVon glatt", () => assert.equal(prozentVon(10000, 1900), 1900));
test("prozentVon rundet 0,5 Cent auf", () => assert.equal(prozentVon(1250, 1900), 238));
test("prozentVon rundet unter 0,5 ab", () => assert.equal(prozentVon(1000, 1949), 195));
test("prozentVon rundet knapp unter 0,5 ab", () => assert.equal(prozentVon(999, 5000), 500));
test("prozentVon 1 Cent bei 50 %", () => assert.equal(prozentVon(1, 5000), 1));
test("prozentVon 1 Cent bei 49,99 %", () => assert.equal(prozentVon(1, 4999), 0));
test("prozentVon negativ rundet von null weg", () => assert.equal(prozentVon(-1250, 1900), -238));
test("prozentVon negativ glatt", () => assert.equal(prozentVon(-10000, 1900), -1900));
test("prozentVon negativ unter 0,5", () => assert.equal(prozentVon(-1, 4999), 0));
test("prozentVon Null", () => assert.equal(prozentVon(0, 1900), 0));
test("prozentVon großer Betrag exakt", () => assert.equal(prozentVon(123456789, 1900), 23456790));
test("Mengenrabatt mit halbem Cent", () => {
  const p = neuePosition("A", 10, 1010, 1900); // 10100 * 5 % = 505
  assert.equal(mengenrabatt(p), 505);
  const q = neuePosition("B", 10, 1005, 1900); // 10050 * 5 % = 502,5 -> 503
  assert.equal(mengenrabatt(q), 503);
  assert.equal(nettobetrag(q), 9547);
});
test("kein Rabatt unter 10 Stück", () => assert.equal(mengenrabatt(neuePosition("A", 9, 1005, 1900)), 0));
test("Gutschrift: negativer Preis, Rabatt von null weg", () => {
  const p = neuePosition("A", 10, -1005, 1900);
  assert.equal(nettobetrag(p), -9547);
});
test("Steuer gerundet in der Summe", () => {
  const s = rechnungssumme([neuePosition("A", 1, 1250, 1900)]);
  assert.deepEqual(s, { netto: 1250, steuer: 238, brutto: 1488, skonto: 0, zuZahlen: 1488 });
});
test("Steuer wird je Satz auf die Summe berechnet", () => {
  const g = steuerJeSatz([neuePosition("A", 1, 1250, 1900), neuePosition("B", 1, 1250, 1900)]);
  assert.deepEqual(g, [{ satz: 1900, netto: 2500, steuer: 475 }]);
});
test("Skonto rundet kaufmännisch", () => {
  const s = rechnungssumme([neuePosition("A", 1, 1250, 1900)], { skonto: 300 }); // 1488 * 3 % = 44,64
  assert.equal(s.skonto, 45);
  assert.equal(s.zuZahlen, 1443);
  const t = rechnungssumme([neuePosition("A", 1, 10000, 700)], { skonto: 50 }); // 10700 * 0,5 % = 53,5
  assert.equal(t.skonto, 54);
});
test("Gutschrift in der Summe", () => {
  const s = rechnungssumme([neuePosition("A", 1, -1250, 1900)], { skonto: 300 });
  assert.deepEqual(s, { netto: -1250, steuer: -238, brutto: -1488, skonto: -45, zuZahlen: -1443 });
});
test("Mischung aus Rechnung und Gutschrift", () => {
  const s = rechnungssumme([neuePosition("A", 3, 1005, 700), neuePosition("B", 1, -1005, 700)]);
  assert.equal(s.netto, 2010);
  assert.equal(s.steuer, 141); // 140,7
});
test("Rechnungstext mit Skonto", () => {
  const text = rechnungstext([neuePosition("A", 1, 1250, 1900)], { skonto: 300 });
  assert.equal(text, "19 %: netto 12,50 €, Steuer 2,38 €\nBrutto: 14,88 €\nSkonto: -0,45 €\nZu zahlen: 14,43 €");
});
test("Rechnungstext ohne Skonto", () => {
  const text = rechnungstext([neuePosition("A", 2, 5000, 1900)]);
  assert.equal(text, "19 %: netto 100,00 €, Steuer 19,00 €\nBrutto: 119,00 €\nZu zahlen: 119,00 €");
});
