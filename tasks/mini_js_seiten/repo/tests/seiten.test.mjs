import test from "node:test";
import assert from "node:assert/strict";
import { seite, seitenzahl, bereichText } from "../src/seiten.mjs";

const liste = Array.from({ length: 45 }, (_, i) => i + 1);

test("zweite Seite", () => assert.deepEqual(seite(liste, 2, 10), [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]));

test("Seitenzahl", () => assert.equal(seitenzahl(45, 10), 5));

test("Bereich erste Seite", () => assert.equal(bereichText(45, 1, 10), "Einträge 1–10 von 45"));

test("Bereich zweite Seite", () => assert.equal(bereichText(45, 2, 10), "Einträge 11–20 von 45"));
