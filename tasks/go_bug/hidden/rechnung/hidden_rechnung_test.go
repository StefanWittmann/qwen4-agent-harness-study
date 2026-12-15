package rechnung

import (
	"strings"
	"testing"
)

func TestHiddenProzentSymmetrisch(t *testing.T) {
	for _, c := range []Cent{1, 5, 49, 50, 250, 1990, 3333, 100001} {
		for _, bp := range []int64{1, 700, 1000, 1900, 2500} {
			if Prozent(-c, bp) != -Prozent(c, bp) {
				t.Errorf("c=%d bp=%d: %d gegen %d", int64(c), bp, int64(Prozent(-c, bp)), int64(Prozent(c, bp)))
			}
		}
	}
}

func TestHiddenProzentHalbeCentNegativ(t *testing.T) {
	cases := []struct {
		c    Cent
		bp   int64
		want Cent
	}{
		{-250, 1900, -48}, {-50, 1000, -5}, {-5, 1000, -1}, {-4, 1000, 0}, {-15, 1000, -2}, {-25, 1000, -3}, {-1990, 700, -139},
	}
	for _, tc := range cases {
		if got := Prozent(tc.c, tc.bp); got != tc.want {
			t.Errorf("Prozent(%d,%d)=%d, erwartet %d", int64(tc.c), tc.bp, int64(got), int64(tc.want))
		}
	}
}

func TestHiddenProzentPositivUnveraendert(t *testing.T) {
	cases := []struct {
		c    Cent
		bp   int64
		want Cent
	}{{250, 1900, 48}, {5, 1000, 1}, {4, 1000, 0}, {15, 1000, 2}, {0, 1900, 0}, {10000, 0, 0}, {1990, 700, 139}}
	for _, tc := range cases {
		if got := Prozent(tc.c, tc.bp); got != tc.want {
			t.Errorf("Prozent(%d,%d)=%d, erwartet %d", int64(tc.c), tc.bp, int64(got), int64(tc.want))
		}
	}
}

func TestHiddenRabattNegativeZeile(t *testing.T) {
	p := Position{Menge: 1, Einzel: -250, RabattBP: 1900}
	if p.Rabatt() != -48 || p.Netto() != -202 {
		t.Fatalf("Rabatt %d Netto %d", int64(p.Rabatt()), int64(p.Netto()))
	}
}

func TestHiddenRabattPositivUndNegativGleichBetrag(t *testing.T) {
	for _, e := range []Cent{333, 1250, 999, 5} {
		a := Position{Menge: 3, Einzel: e, RabattBP: 1250}
		b := Position{Menge: 3, Einzel: -e, RabattBP: 1250}
		if a.Rabatt() != -b.Rabatt() || a.Netto() != -b.Netto() {
			t.Errorf("Einzel %d: Rabatt %d/%d Netto %d/%d", int64(e), int64(a.Rabatt()), int64(b.Rabatt()), int64(a.Netto()), int64(b.Netto()))
		}
	}
}

func TestHiddenGutschriftSteuerJeSatz(t *testing.T) {
	r := beispiel()
	a, g := r.Summe(), r.Gutschrift().Summe()
	for _, satz := range []int64{700, 1900} {
		if g.Steuern[satz] != -a.Steuern[satz] {
			t.Errorf("Satz %d: %d gegen %d", satz, int64(g.Steuern[satz]), int64(a.Steuern[satz]))
		}
	}
	if g.Netto != -a.Netto || g.Brutto != -a.Brutto {
		t.Errorf("Netto/Brutto: %+v gegen %+v", g, a)
	}
}

func TestHiddenGutschriftMitRabatt(t *testing.T) {
	r := Rechnung{Nummer: "R-2", Positionen: []Position{
		{Text: "A", Menge: 3, Einzel: 333, RabattBP: 1250, SteuerBP: 1900},
		{Text: "B", Menge: 7, Einzel: 149, RabattBP: 500, SteuerBP: 700},
	}}
	a, g := r.Summe(), r.Gutschrift().Summe()
	if g.Netto != -a.Netto || g.Steuer != -a.Steuer || g.Brutto != -a.Brutto {
		t.Fatalf("%+v gegen %+v", g, a)
	}
	if Saldo(r, r.Gutschrift()) != 0 {
		t.Fatalf("Saldo %d", int64(Saldo(r, r.Gutschrift())))
	}
}

func TestHiddenSaldoMehrereBelege(t *testing.T) {
	a := beispiel()
	b := Rechnung{Nummer: "R-3", Positionen: []Position{{Text: "X", Menge: 1, Einzel: 250, SteuerBP: 1900}}}
	want := a.Summe().Brutto + b.Summe().Brutto - a.Summe().Brutto
	if got := Saldo(a, b, a.Gutschrift()); got != want {
		t.Fatalf("Saldo %d, erwartet %d", int64(got), int64(want))
	}
}

func TestHiddenSteuerfrei(t *testing.T) {
	r := Rechnung{Nummer: "R-4", Positionen: []Position{{Text: "Porto", Menge: 1, Einzel: 399}}}
	s := r.Gutschrift().Summe()
	if s.Steuer != 0 || s.Brutto != -399 || len(s.Steuern) != 0 {
		t.Fatalf("%+v", s)
	}
}

func TestHiddenBelegGutschrift(t *testing.T) {
	out := Beleg(Rechnung{Nummer: "R-5", Positionen: []Position{{Text: "Kabel", Menge: 1, Einzel: 250, SteuerBP: 1900}}}.Gutschrift())
	for _, want := range []string{"Rechnung G-R-5", "1x Kabel: -2,50 EUR", "Netto: -2,50 EUR", "USt 19%: -0,48 EUR", "Brutto: -2,98 EUR"} {
		if !strings.Contains(out, want) {
			t.Errorf("fehlt %q in\n%s", want, out)
		}
	}
}

func TestHiddenBelegMitRabatt(t *testing.T) {
	r := Rechnung{Nummer: "R-6", Positionen: []Position{{Text: "Stuhl", Menge: 2, Einzel: 4999, RabattBP: 1000, SteuerBP: 1900}}}
	out := Beleg(r)
	for _, want := range []string{"2x Stuhl: 89,98 EUR", "Netto: 89,98 EUR", "USt 19%: 17,10 EUR", "Brutto: 107,08 EUR"} {
		if !strings.Contains(out, want) {
			t.Errorf("fehlt %q in\n%s", want, out)
		}
	}
}

func TestHiddenCentStringTausender(t *testing.T) {
	cases := map[Cent]string{-123456789: "-1.234.567,89 EUR", 100000: "1.000,00 EUR", -5: "-0,05 EUR", 99999: "999,99 EUR"}
	for c, want := range cases {
		if got := c.String(); got != want {
			t.Errorf("%d: %q, erwartet %q", int64(c), got, want)
		}
	}
}

func TestHiddenSaetzeAufsteigend(t *testing.T) {
	s := beispiel().Gutschrift().Summe()
	got := s.Saetze()
	if len(got) != 2 || got[0] != 700 || got[1] != 1900 {
		t.Fatalf("%v", got)
	}
}

func TestHiddenSummeZeilenweiseGegenGruppe(t *testing.T) {
	r := Rechnung{Nummer: "R-8", Positionen: []Position{
		{Text: "a", Menge: 1, Einzel: 10, SteuerBP: 1900},
		{Text: "b", Menge: 1, Einzel: 10, SteuerBP: 1900},
		{Text: "c", Menge: 1, Einzel: 10, SteuerBP: 1900},
	}}
	if got := r.Summe().Steuer; got != 6 {
		t.Fatalf("Steuer %d, erwartet 6", int64(got))
	}
	if got := r.Gutschrift().Summe().Steuer; got != -6 {
		t.Fatalf("Gutschrift Steuer %d, erwartet -6", int64(got))
	}
}
