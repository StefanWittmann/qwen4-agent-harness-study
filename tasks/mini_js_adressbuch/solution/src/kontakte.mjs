/** Ein Kontakt hat { vorname, nachname }. */

/** "Nachname, Vorname" für die Listenanzeige. */
export function anzeigeName(kontakt) {
  return `${kontakt.nachname}, ${kontakt.vorname}`;
}

/** Liste von Anzeigenamen in der gegebenen Reihenfolge. */
export function anzeigeListe(kontakte) {
  return kontakte.map(anzeigeName);
}

const vergleich = new Intl.Collator("de", { sensitivity: "base" }).compare;

/** Neues Array, nach Nachname, dann Vorname geordnet (deutsche Sortierung, ohne Groß-/Kleinschreibung). */
export function sortiert(kontakte) {
  return [...kontakte].sort((a, b) => vergleich(a.nachname, b.nachname) || vergleich(a.vorname, b.vorname));
}
