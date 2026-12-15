package rechnung

import "testing"

func beispiel() Rechnung {
	return Rechnung{Nummer: "R-1", Positionen: []Position{
		{Text: "Schrauben", Menge: 10, Einzel: 25, SteuerBP: 1900},
		{Text: "Buch", Menge: 1, Einzel: 1990, SteuerBP: 700},
	}}
}

func TestSummeGemischteSaetze(t *testing.T) {
	s := beispiel().Summe()
	if s.Netto != 2240 || s.Steuern[1900] != 48 || s.Steuern[700] != 139 || s.Brutto != 2427 {
		t.Fatalf("Summe: %+v", s)
	}
}

func TestRabattZeile(t *testing.T) {
	p := Position{Menge: 3, Einzel: 1000, RabattBP: 1000}
	if p.Rabatt() != 300 || p.Netto() != 2700 {
		t.Fatalf("Rabatt %d Netto %d", p.Rabatt(), p.Netto())
	}
}

func TestGutschriftSteuerIstGegenstueck(t *testing.T) {
	r := beispiel()
	a, g := r.Summe(), r.Gutschrift().Summe()
	if g.Steuer != -a.Steuer {
		t.Fatalf("Steuer der Gutschrift %d, erwartet %d", g.Steuer, -a.Steuer)
	}
	if Saldo(r, r.Gutschrift()) != 0 {
		t.Fatalf("Saldo nicht null")
	}
}
