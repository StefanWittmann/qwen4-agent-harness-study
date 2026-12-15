import test from "node:test";
import assert from "node:assert/strict";
import { parseSchicht, dauerMinuten } from "../src/schicht.mjs";
import { leseSchichten } from "../src/csv.mjs";

test("Tagschicht", () => {
  const s = parseSchicht("2025-03-03;Anna;06:00;14:30;30");
  assert.deepEqual(s, { datum: "2025-03-03", name: "Anna", start: 360, ende: 870, pauseMin: 30 });
  assert.equal(dauerMinuten(s), 480);
});

test("Schicht über Mitternacht", () => {
  const s = parseSchicht("2025-03-03;Ben;22:00;06:00;30");
  assert.equal(s.ende, 1800);
  assert.equal(dauerMinuten(s), 450);
});

test("leseSchichten überspringt Kommentare und nennt die Zeilennummer", () => {
  assert.equal(leseSchichten("# Plan\n\n2025-03-03;Anna;06:00;14:00;0\n").length, 1);
  assert.throws(() => leseSchichten("# Plan\nkaputt"), /Zeile 2/);
});
