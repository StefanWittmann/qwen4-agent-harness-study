// Package woerter zählt Wörter in einem Text.
package woerter

import (
	"fmt"
	"sort"
	"strings"
)

// Eintrag ist ein Wort mit seiner Häufigkeit.
type Eintrag struct {
	Wort   string
	Anzahl int
}

// Rangliste zählt die Wörter von text (Kleinschreibung, Satzzeichen am Rand entfernt) und sortiert sie:
// absteigend nach Anzahl, bei gleicher Anzahl alphabetisch nach Wort. Die Ausgabe ist damit für denselben Text
// immer genau gleich.
func Rangliste(text string) []Eintrag {
	zaehler := map[string]int{}
	for _, w := range strings.Fields(strings.ToLower(text)) {
		if w = strings.Trim(w, ".,;:!?\"()"); w != "" {
			zaehler[w]++
		}
	}
	var liste []Eintrag
	for w, n := range zaehler {
		liste = append(liste, Eintrag{w, n})
	}
	sort.Slice(liste, func(i, j int) bool {
		if liste[i].Anzahl != liste[j].Anzahl {
			return liste[i].Anzahl > liste[j].Anzahl
		}
		return liste[i].Wort < liste[j].Wort
	})
	return liste
}

// Top gibt die ersten n Einträge der Rangliste zeilenweise als "wort: anzahl" aus.
func Top(text string, n int) string {
	var b strings.Builder
	for i, e := range Rangliste(text) {
		if i == n {
			break
		}
		fmt.Fprintf(&b, "%s: %d\n", e.Wort, e.Anzahl)
	}
	return b.String()
}
