/** Größter vorhandener Messwert oder null. */
export function maximum(werte) {
  const da = werte.filter((w) => w !== null);
  return da.length === 0 ? null : Math.max(...da);
}
