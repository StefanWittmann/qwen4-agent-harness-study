// Geldbeträge werden überall als ganze Cent (Integer) geführt, nie als Kommazahl.

/** "1.234,56" -> 123456, "-5,5" -> -550, "7" -> 700. Wirft bei ungültiger Eingabe. */
export function parseBetrag(text) {
  const m = /^(-?)(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{1,2}))?$/.exec(String(text).trim());
  if (!m) throw new Error(`Ungültiger Betrag: ${text}`);
  const euro = Number(m[2].replace(/\./g, ""));
  const cent = m[3] === undefined ? 0 : Number(m[3].padEnd(2, "0"));
  const wert = euro * 100 + cent;
  return m[1] === "-" ? -wert : wert;
}

/** 123456 -> "1.234,56 €", -500 -> "-5,00 €". */
export function formatBetrag(cents) {
  const betrag = Math.abs(cents);
  const euro = String(Math.floor(betrag / 100)).replace(/\B(?=(\d{3})+$)/g, ".");
  const cent = String(betrag % 100).padStart(2, "0");
  return `${cents < 0 ? "-" : ""}${euro},${cent} €`;
}

/**
 * Anteil eines Betrags in Basispunkten (100 Basispunkte = 1 %), auf ganze Cent gerundet.
 * Gerundet wird kaufmännisch: ab einem halben Cent wird von null weg aufgerundet, bei positiven
 * wie bei negativen Beträgen (Gutschriften): 2,5 Cent -> 3 Cent, -2,5 Cent -> -3 Cent.
 */
export function prozentVon(cents, basispunkte) {
  const anteil = Math.floor((Math.abs(cents) * basispunkte + 5000) / 10000);
  return cents < 0 && anteil > 0 ? -anteil : anteil;
}
