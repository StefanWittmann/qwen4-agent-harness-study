// Artikelnummern: zwei Großbuchstaben, Bindestrich, vier Ziffern, z. B. "AB-1234".
const MUSTER = /^[A-Z]{2}-\d{4}$/g;

/** true, wenn der Text (ohne Leerraum am Rand) eine gültige Artikelnummer ist. */
export function istArtikelnummer(text) {
  return MUSTER.test(text.trim());
}
