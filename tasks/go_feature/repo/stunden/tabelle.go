package stunden

import (
	"fmt"
	"strings"
)

// Dauer formatiert Minuten als "H:MM", etwa 450 als "7:30".
func Dauer(minuten int) string {
	return fmt.Sprintf("%d:%02d", minuten/60, minuten%60)
}

// Tabelle druckt die Zeilen als Text. Kopfzeile "Name", "Schichten", "Stunden"; Name linksbündig auf die
// Breite des längsten Namens (mindestens 4), die Zahlenspalten rechtsbündig auf die Breite ihrer Überschrift
// oder des längsten Werts. Die letzte Zeile "Gesamt" summiert Schichten und Stunden. Spalten sind durch
// zwei Leerzeichen getrennt, am Zeilenende steht kein Leerzeichen.
func Tabelle(zeilen []Zeile) string {
	kopf := []string{"Name", "Schichten", "Stunden"}
	var zellen [][]string
	gesamtS, gesamtM := 0, 0
	for _, z := range zeilen {
		zellen = append(zellen, []string{z.Name, fmt.Sprint(z.Schichten), Dauer(z.Minuten)})
		gesamtS += z.Schichten
		gesamtM += z.Minuten
	}
	zellen = append(zellen, []string{"Gesamt", fmt.Sprint(gesamtS), Dauer(gesamtM)})
	return drucken(kopf, zellen)
}

func drucken(kopf []string, zellen [][]string) string {
	breite := make([]int, len(kopf))
	for i, k := range kopf {
		breite[i] = len(k)
	}
	for _, z := range zellen {
		for i, c := range z {
			if n := len([]rune(c)); n > breite[i] {
				breite[i] = n
			}
		}
	}
	var b strings.Builder
	zeile := func(z []string) {
		teile := make([]string, len(z))
		for i, c := range z {
			pad := strings.Repeat(" ", breite[i]-len([]rune(c)))
			if i == 0 {
				teile[i] = c + pad
			} else {
				teile[i] = pad + c
			}
		}
		b.WriteString(strings.TrimRight(strings.Join(teile, "  "), " ") + "\n")
	}
	zeile(kopf)
	for _, z := range zellen {
		zeile(z)
	}
	return b.String()
}
