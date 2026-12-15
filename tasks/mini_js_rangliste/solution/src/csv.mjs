/**
 * Liest Zeilen der Form "Name;Punkte" (eine je Zeile, leere Zeilen werden übersprungen).
 * Ergebnis: [{ name, punkte }], punkte als Zahl.
 */
export function leseZeilen(text) {
  return text
    .split("\n")
    .map((z) => z.trim())
    .filter((z) => z !== "")
    .map((z) => {
      const [name, punkte] = z.split(";");
      return { name: name.trim(), punkte: Number(punkte.trim()) };
    });
}
