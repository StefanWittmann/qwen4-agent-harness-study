import test from "node:test";
import assert from "node:assert/strict";
import { preisInCent, versandkosten, summeText } from "../src/warenkorb.mjs";

test("Preis glatt", () => assert.equal(preisInCent("12,50"), 1250));

test("Versand unter 50 €", () => assert.equal(versandkosten([{ preis: "20,00", menge: 2 }]), 495));

test("Versandfrei über 50 €", () => assert.equal(versandkosten([{ preis: "30,00", menge: 2 }]), 0));

test("Summentext mit Versand", () => {
  assert.equal(summeText([{ preis: "32,05", menge: 1 }]), "Zu zahlen: 37,00 €");
});
