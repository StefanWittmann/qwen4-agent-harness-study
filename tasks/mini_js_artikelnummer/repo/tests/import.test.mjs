import test from "node:test";
import assert from "node:assert/strict";
import { istArtikelnummer } from "../src/nummer.mjs";
import { pruefeImport } from "../src/import.mjs";

test("ungültige Nummer", () => assert.equal(istArtikelnummer("ab-1234"), false));

test("Import trennt gültig und ungültig", () => {
  assert.deepEqual(pruefeImport(["AB-1234", " CD-5678 ", "X-1", "EF-0001"]), {
    gueltig: ["AB-1234", "CD-5678", "EF-0001"],
    ungueltig: ["X-1"],
  });
});
