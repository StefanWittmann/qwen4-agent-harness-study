import { prozentVon } from "./geld.mjs";
import { nettobetrag } from "./position.mjs";

/**
 * Steuer je Steuersatz: Die Nettobeträge aller Positionen mit gleichem Satz werden erst summiert,
 * dann wird die Steuer einmal auf die Summe berechnet (nicht je Position). Sortiert nach Satz aufsteigend.
 * Ergebnis: [{ satz, netto, steuer }]
 */
export function steuerJeSatz(positionen) {
  const gruppen = new Map();
  for (const p of positionen) {
    gruppen.set(p.steuersatz, (gruppen.get(p.steuersatz) ?? 0) + nettobetrag(p));
  }
  return [...gruppen.keys()]
    .sort((a, b) => a - b)
    .map((satz) => ({ satz, netto: gruppen.get(satz), steuer: prozentVon(gruppen.get(satz), satz) }));
}

/**
 * Rechnungssumme. Skonto (Basispunkte, Standard 0) wird vom Bruttobetrag berechnet.
 * Ergebnis: { netto, steuer, brutto, skonto, zuZahlen } in Cent.
 */
export function rechnungssumme(positionen, { skonto = 0 } = {}) {
  const gruppen = steuerJeSatz(positionen);
  const netto = gruppen.reduce((s, g) => s + g.netto, 0);
  const steuer = gruppen.reduce((s, g) => s + g.steuer, 0);
  const brutto = netto + steuer;
  const skontoBetrag = prozentVon(brutto, skonto);
  return { netto, steuer, brutto, skonto: skontoBetrag, zuZahlen: brutto - skontoBetrag };
}
