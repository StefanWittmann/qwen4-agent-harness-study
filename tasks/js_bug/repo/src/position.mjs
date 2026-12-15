import { prozentVon } from "./geld.mjs";

/** Eine Rechnungsposition. Preis in Cent je Stück, Steuersatz in Basispunkten (1900 = 19 %). */
export function neuePosition(name, menge, einzelpreis, steuersatz) {
  return { name, menge, einzelpreis, steuersatz };
}

/** Ab 10 Stück gibt es 5 % Mengenrabatt auf den Positionswert. Ergebnis in Cent, nie negativ. */
export function mengenrabatt(position) {
  const wert = position.menge * position.einzelpreis;
  if (position.menge < 10) return 0;
  return prozentVon(wert, 500);
}

/** Nettobetrag der Position nach Mengenrabatt, in Cent. Gutschriften haben eine negative Menge. */
export function nettobetrag(position) {
  const wert = position.menge * position.einzelpreis;
  const rabatt = position.menge >= 10 ? prozentVon(wert, 500) : 0;
  return wert - rabatt;
}
