/** Einträge der Seite nr (ab 1) bei groesse Einträgen je Seite. */
export function seite(liste, nr, groesse) {
  return liste.slice((nr - 1) * groesse, nr * groesse);
}

/** Anzahl der Seiten; eine leere Liste hat eine (leere) Seite. */
export function seitenzahl(gesamt, groesse) {
  return Math.max(1, Math.ceil(gesamt / groesse));
}
