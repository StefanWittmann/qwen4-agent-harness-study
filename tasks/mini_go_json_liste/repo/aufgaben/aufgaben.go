// Package aufgaben verwaltet eine einfache Aufgabenliste.
package aufgaben

import (
	"bufio"
	"fmt"
	"io"
	"sort"
	"strconv"
	"strings"
)

// Aufgabe ist ein Eintrag der Liste. Prio 1 ist die wichtigste.
type Aufgabe struct {
	Titel    string `json:"titel"`
	Prio     int    `json:"prio"`
	Erledigt bool   `json:"erledigt"`
}

// Lesen liest Zeilen der Form "prio;titel" oder "prio;titel;x" (x = erledigt). Leere Zeilen werden übersprungen.
func Lesen(in io.Reader) ([]Aufgabe, error) {
	var liste []Aufgabe
	sc := bufio.NewScanner(in)
	for nr := 1; sc.Scan(); nr++ {
		zeile := strings.TrimSpace(sc.Text())
		if zeile == "" {
			continue
		}
		teile := strings.Split(zeile, ";")
		prio, err := strconv.Atoi(teile[0])
		if err != nil || len(teile) < 2 || len(teile) > 3 {
			return nil, fmt.Errorf("zeile %d: ungültig: %q", nr, zeile)
		}
		liste = append(liste, Aufgabe{Titel: teile[1], Prio: prio, Erledigt: len(teile) == 3 && teile[2] == "x"})
	}
	return liste, sc.Err()
}

// Offene gibt die nicht erledigten Aufgaben zurück, nach Prio sortiert (bei gleicher Prio in Eingabereihenfolge).
func Offene(liste []Aufgabe) []Aufgabe {
	var erg []Aufgabe
	for _, a := range liste {
		if !a.Erledigt {
			erg = append(erg, a)
		}
	}
	sort.SliceStable(erg, func(i, j int) bool { return erg[i].Prio < erg[j].Prio })
	return erg
}
