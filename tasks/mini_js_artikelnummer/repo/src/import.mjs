import { istArtikelnummer } from "./nummer.mjs";

/** Teilt die Zeilen einer Importliste in gültige und ungültige Nummern (Reihenfolge bleibt erhalten). */
export function pruefeImport(zeilen) {
  const gueltig = [];
  const ungueltig = [];
  for (const zeile of zeilen) {
    (istArtikelnummer(zeile) ? gueltig : ungueltig).push(zeile.trim());
  }
  return { gueltig, ungueltig };
}
