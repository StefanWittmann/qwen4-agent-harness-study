package protokoll

import (
	"bytes"
	"strings"
	"testing"
)

func TestHiddenAnzahlBegrenzt(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf([]string{"-n", "2"}, strings.NewReader(beispiel), &out); err != nil {
		t.Fatal(err)
	}
	if out.String() != "2026-03-02 10:01 ERROR Platte voll\n2026-03-02 10:03 ERROR Netz weg\n" {
		t.Fatalf("%q", out.String())
	}
}

func TestHiddenAnzahlMitStufe(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf([]string{"-stufe", "INFO", "-n", "5"}, strings.NewReader(beispiel), &out); err != nil {
		t.Fatal(err)
	}
	if out.String() != "2026-03-02 10:00 INFO Start\n" {
		t.Fatalf("%q", out.String())
	}
}

func TestHiddenAnzahlEins(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf([]string{"-n", "1"}, strings.NewReader(beispiel), &out); err != nil || strings.Count(out.String(), "\n") != 1 {
		t.Fatalf("%q %v", out.String(), err)
	}
}

func TestHiddenAnzahlUngueltigIstFehler(t *testing.T) {
	for _, wert := range []string{"0", "-3", "zwei", ""} {
		var out bytes.Buffer
		err := Lauf([]string{"-n", wert}, strings.NewReader(beispiel), &out)
		if err == nil {
			t.Errorf("-n %q: Fehler erwartet, Ausgabe %q", wert, out.String())
		} else if out.Len() != 0 {
			t.Errorf("-n %q: bei Fehler keine Ausgabe erwartet, bekommen %q", wert, out.String())
		}
	}
}
