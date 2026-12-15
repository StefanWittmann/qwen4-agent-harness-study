package stunden

import (
	"strings"
	"testing"
)

const daten = `# Name;Datum;Von;Bis;Pause
Anna;2024-03-04;08:00;16:30;30
Anna;2024-03-05;22:00;06:00;30
Bernd;2024-03-04;09:00;12:00;0

Bernd;2024-03-06;09:00;09:10;15
`

func TestLesen(t *testing.T) {
	s, err := Lesen(strings.NewReader(daten))
	if err != nil || len(s) != 4 {
		t.Fatalf("%v %v", s, err)
	}
	if s[0].Netto() != 480 || s[1].Netto() != 450 || s[3].Netto() != 0 {
		t.Fatalf("Netto: %d %d %d", s[0].Netto(), s[1].Netto(), s[3].Netto())
	}
}

func TestLesenFehler(t *testing.T) {
	for _, z := range []string{"Anna;2024-03-04;08:00;16:30", "Anna;04.03.2024;08:00;16:30;0", "Anna;2024-03-04;25:00;16:30;0", "Anna;2024-03-04;08:00;16:30;x"} {
		if _, err := Lesen(strings.NewReader(z)); err == nil {
			t.Errorf("kein Fehler für %q", z)
		}
	}
}

func TestAuswerten(t *testing.T) {
	s, _ := Lesen(strings.NewReader(daten))
	z := Auswerten(s)
	if len(z) != 2 || z[0].Name != "Anna" || z[0].Minuten != 930 || z[0].Schichten != 2 || z[1].Minuten != 180 || z[1].Schichten != 2 {
		t.Fatalf("%+v", z)
	}
}

func TestTabelle(t *testing.T) {
	s, _ := Lesen(strings.NewReader(daten))
	want := "Name    Schichten  Stunden\n" +
		"Anna            2    15:30\n" +
		"Bernd           2     3:00\n" +
		"Gesamt          4    18:30\n"
	if got := Tabelle(Auswerten(s)); got != want {
		t.Fatalf("\n%s\nerwartet\n%s", got, want)
	}
}

func TestLauf(t *testing.T) {
	var out strings.Builder
	if err := Lauf(nil, strings.NewReader(daten), &out); err != nil || !strings.HasPrefix(out.String(), "Name") {
		t.Fatalf("%v\n%s", err, out.String())
	}
	if err := Lauf([]string{"-x"}, strings.NewReader(daten), &out); err == nil {
		t.Fatal("unbekannte Option muss Fehler sein")
	}
}
