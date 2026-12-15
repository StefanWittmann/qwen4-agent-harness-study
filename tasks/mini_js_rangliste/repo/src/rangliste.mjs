/** Absteigend nach Punkten sortiert, bei Gleichstand bleibt die Reihenfolge erhalten. Neues Array. */
export function rangliste(zeilen) {
  return [...zeilen].sort((a, b) => (a.punkte === b.punkte ? 0 : a.punkte < b.punkte ? 1 : -1));
}

/** Namen der ersten n Plätze. */
export function podest(zeilen, n = 3) {
  return rangliste(zeilen).slice(0, n).map((z) => z.name);
}

/** Summe aller Punkte (Zahl). */
export function gesamtpunkte(zeilen) {
  return zeilen.reduce((summe, z) => summe + z.punkte, 0);
}
