/**
 * Liest die Messwerte eines Tages aus einer Zeile wie "12,5;13;;14" (Dezimalkomma, Trenner ";").
 * Leere Felder (Sensor hat nichts geliefert) werden null.
 */
export function leseWerte(zeile) {
  return zeile.split(";").map((feld) => {
    const t = feld.trim();
    return t === "" ? null : parseFloat(t.replace(",", "."));
  });
}
