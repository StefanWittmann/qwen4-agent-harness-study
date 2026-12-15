package text

import "testing"

func TestKurzBleibt(t *testing.T) {
	if got := Kuerzen("Hallo", 10); got != "Hallo" {
		t.Fatalf("%q", got)
	}
	if got := Kuerzen("Hallo", 5); got != "Hallo" {
		t.Fatalf("%q", got)
	}
}

func TestKuerzenMitAuslassung(t *testing.T) {
	if got := Kuerzen("Hallo Welt", 6); got != "Hallo…" {
		t.Fatalf("Kuerzen(\"Hallo Welt\", 6) = %q, erwartet \"Hallo…\"", got)
	}
}

func TestVorschau(t *testing.T) {
	if got := Vorschau("  Einkauf   morgen früh "); got != "Einkauf mor…" {
		t.Fatalf("%q", got)
	}
}
