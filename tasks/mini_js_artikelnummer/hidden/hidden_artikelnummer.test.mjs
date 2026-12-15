import test from "node:test";
import assert from "node:assert/strict";
import { istArtikelnummer } from "./src/nummer.mjs";
import { pruefeImport } from "./src/import.mjs";

test("ungültige Nummer", () => assert.equal(istArtikelnummer("ab-1234"), false));
test("Import trennt gültig und ungültig", () => {
  assert.deepEqual(pruefeImport(["AB-1234", " CD-5678 ", "X-1", "EF-0001"]), {
    gueltig: ["AB-1234", "CD-5678", "EF-0001"],
    ungueltig: ["X-1"],
  });
});
test("gleiche Nummer zweimal hintereinander gültig", () => {
  assert.equal(istArtikelnummer("AB-1234"), true);
  assert.equal(istArtikelnummer("AB-1234"), true);
});
test("viele Prüfungen in Folge", () => {
  const ergebnisse = ["AB-1234", "CD-5678", "EF-9012", "GH-3456"].map((n) => istArtikelnummer(n));
  assert.deepEqual(ergebnisse, [true, true, true, true]);
});
test("Import zweimal hintereinander", () => {
  assert.deepEqual(pruefeImport(["AB-1234"]).gueltig, ["AB-1234"]);
  assert.deepEqual(pruefeImport(["CD-5678"]).gueltig, ["CD-5678"]);
});
