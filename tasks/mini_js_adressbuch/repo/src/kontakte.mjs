/** Ein Kontakt hat { vorname, nachname }. */

/** "Nachname, Vorname" für die Listenanzeige. */
export function anzeigeName(kontakt) {
  return `${kontakt.nachname}, ${kontakt.vorname}`;
}

/** Liste von Anzeigenamen in der gegebenen Reihenfolge. */
export function anzeigeListe(kontakte) {
  return kontakte.map(anzeigeName);
}
