package stunden

import "sort"

// Zeile ist das Ergebnis je Person.
type Zeile struct {
	Name      string
	Schichten int
	Minuten   int // bezahlte Minuten insgesamt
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
