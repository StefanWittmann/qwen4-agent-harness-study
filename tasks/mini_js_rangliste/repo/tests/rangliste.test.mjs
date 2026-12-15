import test from "node:test";
import assert from "node:assert/strict";
import { leseZeilen } from "../src/csv.mjs";
import { rangliste, podest } from "../src/rangliste.mjs";

test("Zeilen lesen", () => {
  assert.deepEqual(leseZeilen("Anna;9\n\nBen;7\n").map((z) => z.name), ["Anna", "Ben"]);
});

test("Rangliste einstellig", () => {
  assert.deepEqual(rangliste(leseZeilen("Anna;3\nBen;7\nCem;5")).map((z) => z.name), ["Ben", "Cem", "Anna"]);
});

test("Podest mit zweistelligen Punkten", () => {
  assert.deepEqual(podest(leseZeilen("Anna;9\nBen;10\nCem;2\nDora;12")), ["Dora", "Ben", "Anna"]);
});
