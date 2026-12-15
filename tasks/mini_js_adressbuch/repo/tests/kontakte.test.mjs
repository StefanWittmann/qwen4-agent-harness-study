import test from "node:test";
import assert from "node:assert/strict";
import { anzeigeListe, sortiert } from "../src/kontakte.mjs";

const k = (vorname, nachname) => ({ vorname, nachname });

test("Anzeige", () => assert.deepEqual(anzeigeListe([k("Eva", "Kurz")]), ["Kurz, Eva"]));

test("nach Nachname", () => {
  const liste = [k("Eva", "Schulz"), k("Jan", "Becker"), k("Ina", "Meier")];
  assert.deepEqual(anzeigeListe(sortiert(liste)), ["Becker, Jan", "Meier, Ina", "Schulz, Eva"]);
});

test("Kleinschreibung egal", () => {
  const liste = [k("Tom", "berg"), k("Lea", "Alt"), k("Max", "Christ")];
  assert.deepEqual(anzeigeListe(sortiert(liste)), ["Alt, Lea", "berg, Tom", "Christ, Max"]);
});

test("gleicher Nachname nach Vorname", () => {
  const liste = [k("Paul", "Weber"), k("Anna", "Weber")];
  assert.deepEqual(anzeigeListe(sortiert(liste)), ["Weber, Anna", "Weber, Paul"]);
});
