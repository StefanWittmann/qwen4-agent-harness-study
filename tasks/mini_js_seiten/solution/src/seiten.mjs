/** Einträge der Seite nr (ab 1) bei groesse Einträgen je Seite. */
export function seite(liste, nr, groesse) {
  return liste.slice((nr - 1) * groesse, nr * groesse);
}

/** Anzahl der Seiten; eine leere Liste hat eine (leere) Seite. */
export function seitenzahl(gesamt, groesse) {
  return Math.max(1, Math.ceil(gesamt / groesse));
}

/** "Einträge 11–20 von 45": erster und letzter Eintrag der Seite nr (beide einschließlich, ab 1). */
export function bereichText(gesamt, nr, groesse) {
  const von = (nr - 1) * groesse + 1;
  const bis = Math.min(nr * groesse, gesamt);
  return `Einträge ${von}–${bis} von ${gesamt}`;
}
