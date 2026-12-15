package rechnung

import "sort"

// Rechnung ist eine Folge von Positionen. Ihre Gutschrift hat dieselben Zeilen mit negativen Preisen.
type Rechnung struct {
	Nummer     string
	Positionen []Position
}

// Summe fasst die Beträge einer Rechnung zusammen.
type Summe struct {
	Netto   Cent
	Steuer  Cent
	Brutto  Cent
	Steuern map[int64]Cent // Steuerbetrag je Satz in Basispunkten
}

// Gutschrift liefert die Gegenrechnung: gleiche Zeilen, Einzelpreise mit umgekehrtem Vorzeichen.
func (r Rechnung) Gutschrift() Rechnung {
	g := Rechnung{Nummer: "G-" + r.Nummer}
	for _, p := range r.Positionen {
		p.Einzel = -p.Einzel
		g.Positionen = append(g.Positionen, p)
	}
	return g
}

// Summe rechnet die Steuer je Steuersatz einmal auf die Nettosumme dieses Satzes
// (nicht zeilenweise) und addiert die Sätze.
func (r Rechnung) Summe() Summe {
	s := Summe{Steuern: map[int64]Cent{}}
	netto := map[int64]Cent{}
	for _, p := range r.Positionen {
		netto[p.SteuerBP] += p.Netto()
		s.Netto += p.Netto()
	}
	for satz, n := range netto {
		st := Prozent(n, satz)
		if st != 0 {
			s.Steuern[satz] = st
		}
		s.Steuer += st
	}
	s.Brutto = s.Netto + s.Steuer
	return s
}

// Saetze liefert die vorkommenden Steuersätze der Summe aufsteigend.
func (s Summe) Saetze() []int64 {
	var out []int64
	for satz := range s.Steuern {
		out = append(out, satz)
	}
	sort.Slice(out, func(i, j int) bool { return out[i] < out[j] })
	return out
}
