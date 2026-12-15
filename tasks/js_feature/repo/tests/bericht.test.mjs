import test from "node:test";
import assert from "node:assert/strict";
import { leseSchichten } from "../src/csv.mjs";
import { erstelleBericht, formatBericht } from "../src/bericht.mjs";

const PLAN = `2025-03-03;Ben;22:00;06:00;30
2025-03-03;Anna;06:00;14:30;30
2025-03-04;Anna;06:00;14:00;0
`;

test("Bericht je Person, alphabetisch", () => {
  const zeilen = erstelleBericht(leseSchichten(PLAN));
  assert.deepEqual(zeilen, [
    { name: "Anna", schichten: 2, minuten: 960 },
    { name: "Ben", schichten: 1, minuten: 450 },
  ]);
});

test("formatBericht", () => {
  const text = formatBericht(erstelleBericht(leseSchichten(PLAN)));
  assert.equal(text, "Name      Schichten  Stunden\nAnna              2  16:00\nBen               1  7:30");
});
