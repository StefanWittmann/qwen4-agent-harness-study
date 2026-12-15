import test from "node:test";
import assert from "node:assert/strict";
import { parseZeit, formatDauer } from "./src/zeit.mjs";
import * as schichtModul from "./src/schicht.mjs";

const { parseSchicht, dauerMinuten } = schichtModul;
const nachtMinuten = (s) => schichtModul.nachtMinuten(s);
import { leseSchichten } from "./src/csv.mjs";
import { erstelleBericht, formatBericht } from "./src/bericht.mjs";

const S = (von, bis, pause = 0, name = "X") => parseSchicht(`2025-03-03;${name};${von};${bis};${pause}`);
const PLAN = `2025-03-03;Ben;22:00;06:00;30
2025-03-03;Anna;06:00;14:30;30
2025-03-04;Anna;06:00;14:00;0
`;

test("alt: parseZeit und formatDauer", () => {
  assert.equal(parseZeit("06:30"), 390);
  assert.equal(formatDauer(450), "7:30");
});
test("alt: Schicht über Mitternacht", () => assert.equal(dauerMinuten(S("22:00", "06:00", 30)), 450));
test("alt: leseSchichten Zeilennummer", () => assert.throws(() => leseSchichten("# Plan\nkaputt"), /Zeile 2/));
test("alt: Bericht ohne Option hat kein Nachtfeld", () => {
  assert.deepEqual(erstelleBericht(leseSchichten(PLAN)), [
    { name: "Anna", schichten: 2, minuten: 960 },
    { name: "Ben", schichten: 1, minuten: 450 },
  ]);
});
test("alt: formatBericht ohne Nachtfeld", () => {
  assert.equal(
    formatBericht(erstelleBericht(leseSchichten(PLAN))),
    "Name      Schichten  Stunden\nAnna              2  16:00\nBen               1  7:30",
  );
});
test("nacht: reine Tagschicht", () => assert.equal(nachtMinuten(S("06:00", "14:30", 30)), 0));
test("nacht: Tagschicht bis 22:00", () => assert.equal(nachtMinuten(S("14:00", "22:00")), 0));
test("nacht: Beginn 22:00 zählt, 06:00 Ende zählt nicht mehr", () => assert.equal(nachtMinuten(S("22:00", "06:00")), 480));
test("nacht: Nachtschicht mit Pause", () => assert.equal(nachtMinuten(S("22:00", "06:00", 30)), 450));
test("nacht: Spätschicht über Mitternacht, Pause vom Tag", () => assert.equal(nachtMinuten(S("18:00", "02:00", 30)), 240));
test("nacht: Pause größer als Tagesanteil mindert die Nacht", () => assert.equal(nachtMinuten(S("20:00", "02:00", 150)), 210));
test("nacht: Frühschicht beginnt in der Nacht", () => assert.equal(nachtMinuten(S("04:00", "12:00", 30)), 120));
test("nacht: Schicht nach Mitternacht am selben Tag", () => assert.equal(nachtMinuten(S("00:00", "02:00")), 120));
test("nacht: Schicht von 21:00 bis 23:00", () => assert.equal(nachtMinuten(S("21:00", "23:00")), 60));
test("nacht: 24-Stunden-Schicht", () => assert.equal(nachtMinuten(S("08:00", "08:00", 60)), 480));
test("nacht: Pause größer als alles ist nie negativ", () => assert.equal(nachtMinuten(S("23:00", "01:00", 500)), 0));
test("nacht: ganze Pause in der Nachtschicht", () => assert.equal(nachtMinuten(S("22:00", "06:00", 480)), 0));
test("bericht: Option summiert Nachtminuten je Person", () => {
  const zeilen = erstelleBericht(leseSchichten(PLAN), { nacht: true });
  assert.deepEqual(zeilen, [
    { name: "Anna", schichten: 2, minuten: 960, nachtMinuten: 0 },
    { name: "Ben", schichten: 1, minuten: 450, nachtMinuten: 450 },
  ]);
});
test("bericht: Person mit mehreren Schichten summiert", () => {
  const plan = "2025-03-03;Cora;22:00;06:00;0\n2025-03-04;Cora;18:00;02:00;30\n2025-03-05;Cora;08:00;16:00;0\n";
  const zeilen = erstelleBericht(leseSchichten(plan), { nacht: true });
  assert.equal(zeilen[0].nachtMinuten, 480 + 240);
  assert.equal(zeilen[0].minuten, 480 + 450 + 480);
});
test("bericht: Option false verhält sich wie ohne", () => {
  assert.deepEqual(erstelleBericht(leseSchichten(PLAN), { nacht: false }), erstelleBericht(leseSchichten(PLAN)));
});
test("bericht: Option verändert Stunden nicht", () => {
  const a = erstelleBericht(leseSchichten(PLAN));
  const b = erstelleBericht(leseSchichten(PLAN), { nacht: true });
  assert.deepEqual(b.map((z) => [z.name, z.schichten, z.minuten]), a.map((z) => [z.name, z.schichten, z.minuten]));
});
test("format: Spalte Nacht", () => {
  const text = formatBericht(erstelleBericht(leseSchichten(PLAN), { nacht: true }));
  assert.equal(
    text,
    "Name      Schichten  Stunden  Nacht\nAnna              2  16:00  0:00\nBen               1  7:30  7:30",
  );
});
test("format: leere Liste liefert nur die alte Kopfzeile", () => {
  assert.equal(formatBericht(erstelleBericht([], { nacht: true })), "Name      Schichten  Stunden");
});
