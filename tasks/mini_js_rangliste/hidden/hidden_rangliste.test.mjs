import test from "node:test";
import assert from "node:assert/strict";
import { leseZeilen } from "./src/csv.mjs";
import { rangliste, podest, gesamtpunkte } from "./src/rangliste.mjs";

test("Zeilen lesen", () => assert.deepEqual(leseZeilen("Anna;9\n\nBen;7\n").map((z) => z.name), ["Anna", "Ben"]));
test("Rangliste einstellig", () => {
  assert.deepEqual(rangliste(leseZeilen("Anna;3\nBen;7\nCem;5")).map((z) => z.name), ["Ben", "Cem", "Anna"]);
});
test("Podest mit zweistelligen Punkten", () => {
  assert.deepEqual(podest(leseZeilen("Anna;9\nBen;10\nCem;2\nDora;12")), ["Dora", "Ben", "Anna"]);
});
test("Gleichstand bleibt stabil", () => {
  assert.deepEqual(podest(leseZeilen("Anna;10\nBen;9\nCem;10"), 3), ["Anna", "Cem", "Ben"]);
});
test("Punkte werden als Zahl gelesen", () => assert.equal(leseZeilen("Anna; 9 ")[0].punkte, 9));
test("Gesamtpunkte als Zahl", () => assert.equal(gesamtpunkte(leseZeilen("Anna;9\nBen;10\nCem;2")), 21));
