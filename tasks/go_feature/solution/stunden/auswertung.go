package stunden

import (
	"fmt"
	"sort"
	"time"
)

// Zeile ist das Ergebnis je Person.
type Zeile struct {
	Name         string
	Schichten    int
	Minuten      int // bezahlte Minuten insgesamt
	Ueberstunden int // Minuten über dem Wochensoll, Wochen einzeln gerechnet
}

// Auswerten summiert die bezahlten Minuten je Person. Das Ergebnis ist nach Name sortiert.
func Auswerten(schichten []Schicht) []Zeile {
	je := map[string]*Zeile{}
	for _, s := range schichten {
		z := je[s.Name]
		if z == nil {
			z = &Zeile{Name: s.Name}
			je[s.Name] = z
		}
		z.Schichten++
		z.Minuten += s.Netto()
	}
	var out []Zeile
	for _, z := range je {
		out = append(out, *z)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Name < out[j].Name })
	return out
}

// Optionen steuern die Auswertung.
type Optionen struct {
	SollMinutenProWoche int // 0: keine Überstundenauswertung
}

type woche struct {
	name string
	jahr int
	kw   int
}

// AuswertenMit wie Auswerten, zusätzlich mit Überstunden je Person (ISO-Woche des Schichtbeginns).
func AuswertenMit(schichten []Schicht, opt Optionen) ([]Zeile, error) {
	if opt.SollMinutenProWoche < 0 {
		return nil, fmt.Errorf("negatives Wochensoll: %d", opt.SollMinutenProWoche)
	}
	zeilen := Auswerten(schichten)
	if opt.SollMinutenProWoche == 0 {
		return zeilen, nil
	}
	je := map[woche]int{}
	for _, s := range schichten {
		j, kw := s.Datum.In(time.UTC).ISOWeek()
		je[woche{s.Name, j, kw}] += s.Netto()
	}
	ueber := map[string]int{}
	for w, m := range je {
		if m > opt.SollMinutenProWoche {
			ueber[w.name] += m - opt.SollMinutenProWoche
		}
	}
	for i := range zeilen {
		zeilen[i].Ueberstunden = ueber[zeilen[i].Name]
	}
	return zeilen, nil
}
