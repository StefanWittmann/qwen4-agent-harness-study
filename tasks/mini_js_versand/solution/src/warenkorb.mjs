// Beträge werden intern immer als ganze Cent (Integer) geführt.

/** Preis aus dem Katalog als Text, z. B. "12,99" -> 1299 Cent. */
export function preisInCent(text) {
  const [euro, cent = "0"] = text.trim().split(",");
  return Number(euro) * 100 + Number(cent.padEnd(2, "0"));
}

/** Summe aller Posten ({ preis: "12,99", menge: 2 }) in Cent. */
export function zwischensumme(posten) {
  return posten.reduce((summe, p) => summe + preisInCent(p.preis) * p.menge, 0);
}

/** Ab 50,00 € Warenwert ist der Versand frei, sonst kostet er 4,95 €. Ergebnis in Cent. */
export function versandkosten(posten) {
  return zwischensumme(posten) >= 5000 ? 0 : 495;
}

/** 1299 -> "12,99 €" */
export function formatCent(cent) {
  return `${Math.floor(cent / 100)},${String(cent % 100).padStart(2, "0")} €`;
}

/** Text für die Kasse: Warenwert plus Versand. */
export function summeText(posten) {
  return `Zu zahlen: ${formatCent(zwischensumme(posten) + versandkosten(posten))}`;
}
