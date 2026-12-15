import test from "node:test";
import assert from "node:assert/strict";
import { leseWerte } from "../src/messung.mjs";
import { maximum, mittelwert } from "../src/statistik.mjs";

test("Maximum", () => assert.equal(maximum(leseWerte("12,5;13;;14")), 14));

test("Mittelwert aller Werte", () => assert.equal(mittelwert(leseWerte("10;20;30")), 20));

test("Mittelwert gerundet", () => assert.equal(mittelwert(leseWerte("10;10;11")), 10.3));

test("Mittelwert ohne leere Felder", () => assert.equal(mittelwert(leseWerte("10;;20")), 15));
