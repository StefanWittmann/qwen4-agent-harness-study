package text

import (
	"testing"
	"unicode/utf8"
)

func TestHiddenUmlautPasst(t *testing.T) {
	for _, s := range []string{"Größe", "Übermaß", "Äpfel"} {
		if got := Kuerzen(s, utf8.RuneCountInString(s)); got != s {
			t.Errorf("Kuerzen(%q, %d) = %q, erwartet unverändert", s, utf8.RuneCountInString(s), got)
		}
	}
}

func TestHiddenUmlautGekuerzt(t *testing.T) {
	if got := Kuerzen("Übergrößenträger", 6); got != "Überg…" {
		t.Fatalf("%q, erwartet \"Überg…\"", got)
	}
	if got := Vorschau("Größenänderung im Büro"); got != "Größenänder…" {
		t.Fatalf("Vorschau %q", got)
	}
}

func TestHiddenImmerGueltigUndGenauMax(t *testing.T) {
	s := "äöüßäöüßäöüß"
	for max := 1; max < 12; max++ {
		got := Kuerzen(s, max)
		if !utf8.ValidString(got) || utf8.RuneCountInString(got) != max {
			t.Errorf("max %d: %q (gültig %v, %d Zeichen)", max, got, utf8.ValidString(got), utf8.RuneCountInString(got))
		}
	}
}

func TestHiddenAsciiUnveraendert(t *testing.T) {
	if got := Kuerzen("abcdef", 3); got != "ab…" {
		t.Fatalf("%q", got)
	}
}
