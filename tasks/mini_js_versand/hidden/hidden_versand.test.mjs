import test from "node:test";
import assert from "node:assert/strict";
import { preisInCent, zwischensumme, versandkosten, summeText } from "./src/warenkorb.mjs";

test("Preis glatt", () => assert.equal(preisInCent("12,50"), 1250));
test("Versand unter 50 €", () => assert.equal(versandkosten([{ preis: "20,00", menge: 2 }]), 495));
test("Versandfrei über 50 €", () => assert.equal(versandkosten([{ preis: "30,00", menge: 2 }]), 0));
test("Summentext mit Versand", () => assert.equal(summeText([{ preis: "32,05", menge: 1 }]), "Zu zahlen: 37,00 €"));
test("Zwischensumme in ganzen Cent", () => {
  assert.equal(zwischensumme([{ preis: "0,29", menge: 1 }]), 29);
  assert.equal(zwischensumme([{ preis: "1,15", menge: 3 }]), 345);
});
test("Versandfrei bei genau 50,00 €", () => {
  assert.equal(versandkosten([{ preis: "9,20", menge: 1 }, { preis: "40,80", menge: 1 }]), 0);
  assert.equal(versandkosten([{ preis: "10,20", menge: 1 }, { preis: "39,80", menge: 1 }]), 0);
});
test("Summentext bei genau 50,00 €", () => {
  assert.equal(summeText([{ preis: "9,95", menge: 1 }, { preis: "40,05", menge: 1 }]), "Zu zahlen: 50,00 €");
});
