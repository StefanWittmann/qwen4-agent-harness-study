import test from "node:test";
import assert from "node:assert/strict";
import { parseBetrag, formatBetrag, prozentVon } from "../src/geld.mjs";

test("parseBetrag", () => {
  assert.equal(parseBetrag("1.234,56"), 123456);
  assert.equal(parseBetrag("-5,5"), -550);
  assert.equal(parseBetrag("7"), 700);
  assert.throws(() => parseBetrag("abc"));
});

test("formatBetrag", () => {
  assert.equal(formatBetrag(123456), "1.234,56 €");
  assert.equal(formatBetrag(-500), "-5,00 €");
  assert.equal(formatBetrag(5), "0,05 €");
});

test("prozentVon bei glatten Werten", () => {
  assert.equal(prozentVon(10000, 1900), 1900);
  assert.equal(prozentVon(2000, 500), 100);
});
