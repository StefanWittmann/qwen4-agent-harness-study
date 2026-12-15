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
	return TabelleMit(zeilen, Optionen{})
}

// TabelleMit wie Tabelle; bei SollMinutenProWoche > 0 mit vierter Spalte "Ueberstunden".
func TabelleMit(zeilen []Zeile, opt Optionen) string {
	mit := opt.SollMinutenProWoche > 0
	kopf := []string{"Name", "Schichten", "Stunden"}
	var zellen [][]string
	if mit {
		kopf = append(kopf, "Ueberstunden")
	}
	gesamtS, gesamtM, gesamtU := 0, 0, 0
	for _, z := range zeilen {
		zelle := []string{z.Name, fmt.Sprint(z.Schichten), Dauer(z.Minuten)}
		if mit {
			zelle = append(zelle, Dauer(z.Ueberstunden))
		}
		zellen = append(zellen, zelle)
		gesamtS += z.Schichten
		gesamtM += z.Minuten
		gesamtU += z.Ueberstunden
	}
	summe := []string{"Gesamt", fmt.Sprint(gesamtS), Dauer(gesamtM)}
	if mit {
		summe = append(summe, Dauer(gesamtU))
	}
	zellen = append(zellen, summe)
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
