// Funktionen auf Messreihen (Arrays von Zahlen in Messreihenfolge). Die übergebenen Arrays bleiben unverändert.

/** Median: mittlerer Wert der sortierten Reihe, bei gerader Anzahl der Mittelwert der beiden mittleren. */
export function median(werte) {
  const sortiert = [...werte].sort((a, b) => a - b);
  const mitte = Math.floor(sortiert.length / 2);
  return sortiert.length % 2 === 1 ? sortiert[mitte] : (sortiert[mitte - 1] + sortiert[mitte]) / 2;
}

/** Überblick über eine Messreihe: Median, erster und letzter Messwert, Anzahl. */
export function zusammenfassung(werte) {
  return {
    median: median(werte),
    erster: werte[0],
    letzter: werte[werte.length - 1],
    anzahl: werte.length,
  };
}
