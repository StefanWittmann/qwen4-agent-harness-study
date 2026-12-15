import { formatBetrag } from "./geld.mjs";
import { rechnungssumme, steuerJeSatz } from "./rechnung.mjs";

/** Textfassung der Rechnung: je Steuersatz eine Zeile, dann Summen. Skonto-Zeile nur, wenn Skonto > 0 ist. */
export function rechnungstext(positionen, optionen = {}) {
  const zeilen = [];
  for (const g of steuerJeSatz(positionen)) {
    zeilen.push(`${g.satz / 100} %: netto ${formatBetrag(g.netto)}, Steuer ${formatBetrag(g.steuer)}`);
  }
  const s = rechnungssumme(positionen, optionen);
  zeilen.push(`Brutto: ${formatBetrag(s.brutto)}`);
  if (s.skonto > 0) zeilen.push(`Skonto: -${formatBetrag(s.skonto)}`);
  zeilen.push(`Zu zahlen: ${formatBetrag(s.zuZahlen)}`);
  return zeilen.join("\n");
}
