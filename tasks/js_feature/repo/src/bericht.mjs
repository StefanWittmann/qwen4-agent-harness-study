import { dauerMinuten } from "./schicht.mjs";
import { formatDauer } from "./zeit.mjs";

/** Eine Zeile je Person, alphabetisch nach Name: { name, schichten, minuten }. */
export function erstelleBericht(schichten) {
  const je = new Map();
  for (const s of schichten) {
    const z = je.get(s.name) ?? { name: s.name, schichten: 0, minuten: 0 };
    z.schichten += 1;
    z.minuten += dauerMinuten(s);
    je.set(s.name, z);
  }
  return [...je.values()].sort((a, b) => a.name.localeCompare(b.name, "de"));
}

/** Tabelle als Text: Kopfzeile, dann je Person "Name  Schichten  h:mm" mit Name auf 8 Zeichen aufgefüllt. */
export function formatBericht(zeilen) {
  const kopf = "Name      Schichten  Stunden";
  const body = zeilen.map((z) => `${z.name.padEnd(8)}  ${String(z.schichten).padStart(9)}  ${formatDauer(z.minuten)}`);
  return [kopf, ...body].join("\n");
}
