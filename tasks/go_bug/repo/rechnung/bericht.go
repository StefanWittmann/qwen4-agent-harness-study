package rechnung

import (
	"fmt"
	"strings"
)

// Beleg druckt eine Rechnung als Text: eine Zeile je Position, dann Netto, Steuer je Satz, Brutto.
func Beleg(r Rechnung) string {
	var b strings.Builder
	fmt.Fprintf(&b, "Rechnung %s\n", r.Nummer)
	for _, p := range r.Positionen {
		fmt.Fprintf(&b, "%dx %s: %s\n", p.Menge, p.Text, p.Netto())
	}
	s := r.Summe()
	fmt.Fprintf(&b, "Netto: %s\n", s.Netto)
	for _, satz := range s.Saetze() {
		fmt.Fprintf(&b, "USt %d%%: %s\n", satz/100, s.Steuern[satz])
	}
	fmt.Fprintf(&b, "Brutto: %s\n", s.Brutto)
	return b.String()
}

// Saldo ist die Summe der Bruttobeträge mehrerer Belege, Gutschriften zählen negativ mit.
func Saldo(belege ...Rechnung) Cent {
	var t Cent
	for _, r := range belege {
		t += r.Summe().Brutto
	}
	return t
}
