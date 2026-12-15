import { parseSchicht } from "./schicht.mjs";

/** Liest den Schichtplan. Leere Zeilen und Zeilen mit # am Anfang werden übersprungen, Fehler nennen die Zeilennummer. */
export function leseSchichten(text) {
  const ergebnis = [];
  text.split(/\r?\n/).forEach((zeile, i) => {
    if (zeile.trim() === "" || zeile.trim().startsWith("#")) return;
    try {
      ergebnis.push(parseSchicht(zeile));
    } catch (e) {
      throw new Error(`Zeile ${i + 1}: ${e.message}`);
    }
  });
  return ergebnis;
}
