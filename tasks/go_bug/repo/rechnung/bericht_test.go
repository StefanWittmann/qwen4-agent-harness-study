package rechnung

import (
	"strings"
	"testing"
)

func TestBelegZeilen(t *testing.T) {
	out := Beleg(Rechnung{Nummer: "R-7", Positionen: []Position{{Text: "Kaffee", Menge: 2, Einzel: 1250, SteuerBP: 700}}})
	for _, want := range []string{"Rechnung R-7", "2x Kaffee: 25,00 EUR", "Netto: 25,00 EUR", "USt 7%: 1,75 EUR", "Brutto: 26,75 EUR"} {
		if !strings.Contains(out, want) {
			t.Errorf("fehlt %q in\n%s", want, out)
		}
	}
}
