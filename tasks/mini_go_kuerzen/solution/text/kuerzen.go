// Package text bereitet Titel für eine schmale Listenansicht auf.
package text

import "strings"

// Kuerzen kürzt s auf höchstens max Zeichen. Passt s, kommt es unverändert zurück. Sonst endet das Ergebnis auf
// "…", und das Auslassungszeichen zählt mit: Das Ergebnis hat dann genau max Zeichen. Zeichen heißt hier
// Unicode-Zeichen, nicht Byte: "Größe" hat 5 Zeichen. max ist mindestens 1.
func Kuerzen(s string, max int) string {
	r := []rune(s)
	if len(r) <= max {
		return s
	}
	return string(r[:max-1]) + "…"
}

// Vorschau macht aus einem Titel eine Zeile der Listenansicht: Leerraum zusammengezogen, höchstens 12 Zeichen.
func Vorschau(titel string) string {
	return Kuerzen(strings.Join(strings.Fields(titel), " "), 12)
}
