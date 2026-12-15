/** "06:30" -> 390 (Minuten seit Mitternacht). Wirft bei ungültiger Eingabe. */
export function parseZeit(text) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(text).trim());
  if (!m || Number(m[1]) > 23 || Number(m[2]) > 59) throw new Error(`Ungültige Uhrzeit: ${text}`);
  return Number(m[1]) * 60 + Number(m[2]);
}

/** 450 -> "7:30", 0 -> "0:00". */
export function formatDauer(minuten) {
  return `${Math.floor(minuten / 60)}:${String(minuten % 60).padStart(2, "0")}`;
}
