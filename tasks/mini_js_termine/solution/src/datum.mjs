// Datumsangaben im deutschen Format "TT.MM.JJJJ", gerechnet in lokaler Zeit.

const WOCHENTAGE = ["Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"];
const zwei = (n) => String(n).padStart(2, "0");

/** "15.03.2026" -> Date für den 15. März 2026, 0 Uhr lokal. */
export function parseDatum(text) {
  const [tag, monat, jahr] = text.split(".").map(Number);
  return new Date(jahr, monat - 1, tag);
}

/** Date -> "TT.MM.JJJJ" */
export function formatDatum(datum) {
  return `${zwei(datum.getDate())}.${zwei(datum.getMonth() + 1)}.${datum.getFullYear()}`;
}

/** Datum plus n Tage (n darf negativ sein), wieder als Text. */
export function plusTage(text, n) {
  const d = parseDatum(text);
  d.setDate(d.getDate() + n);
  return formatDatum(d);
}

/** Name des Wochentags, z. B. "Sonntag". */
export function wochentag(text) {
  return WOCHENTAGE[parseDatum(text).getDay()];
}
