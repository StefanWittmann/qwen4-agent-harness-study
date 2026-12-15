import { parseZeit } from "./zeit.mjs";

/**
 * Eine Zeile "2025-03-03;Anna;06:00;14:30;30" (Datum;Name;Beginn;Ende;Pause in Minuten) -> Schicht.
 * Ist das Ende nicht nach dem Beginn, endet die Schicht am Folgetag (Ende wird um 1440 verschoben).
 */
export function parseSchicht(zeile) {
  const teile = zeile.split(";").map((t) => t.trim());
  if (teile.length !== 5) throw new Error(`Falsche Spaltenzahl: ${zeile}`);
  const [datum, name, von, bis, pause] = teile;
  const start = parseZeit(von);
  let ende = parseZeit(bis);
  if (ende <= start) ende += 1440;
  const pauseMin = Number(pause);
  if (!Number.isInteger(pauseMin) || pauseMin < 0) throw new Error(`Ungültige Pause: ${pause}`);
  return { datum, name, start, ende, pauseMin };
}

/** Bezahlte Minuten: Dauer minus Pause, nie negativ. */
export function dauerMinuten(schicht) {
  return Math.max(0, schicht.ende - schicht.start - schicht.pauseMin);
}
