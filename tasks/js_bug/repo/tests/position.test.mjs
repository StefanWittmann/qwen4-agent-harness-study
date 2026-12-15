import test from "node:test";
import assert from "node:assert/strict";
import { neuePosition, mengenrabatt, nettobetrag } from "../src/position.mjs";

test("kein Rabatt unter 10 Stück", () => {
  const p = neuePosition("Schraube", 9, 1000, 1900);
  assert.equal(mengenrabatt(p), 0);
  assert.equal(nettobetrag(p), 9000);
});

test("5 % Rabatt ab 10 Stück", () => {
  const p = neuePosition("Schraube", 10, 1000, 1900);
  assert.equal(mengenrabatt(p), 500);
  assert.equal(nettobetrag(p), 9500);
});
