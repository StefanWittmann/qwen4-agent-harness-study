/** Größter vorhandener Messwert oder null. */
export function maximum(werte) {
  const da = werte.filter((w) => w !== null);
  return da.length === 0 ? null : Math.max(...da);
}

/** Durchschnitt aller vorhandenen Messwerte, auf eine Nachkommastelle gerundet, oder null. */
export function mittelwert(werte) {
  const da = werte.filter((w) => typeof w === "number" && Number.isFinite(w));
  if (da.length === 0) return null;
  const summe = da.reduce((s, w) => s + w, 0);
  return Math.round((summe / da.length) * 10) / 10;
}
