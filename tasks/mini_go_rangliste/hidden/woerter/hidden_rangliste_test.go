package woerter

import "testing"

func TestHiddenGleichstandAlphabetisch(t *testing.T) {
	for runde := 0; runde < 30; runde++ {
		got := Top("Kiwi Apfel Mango Birne Dattel Feige Zitrone Banane Apfel Birne", 10)
		want := "apfel: 2\nbirne: 2\nbanane: 1\ndattel: 1\nfeige: 1\nkiwi: 1\nmango: 1\nzitrone: 1\n"
		if got != want {
			t.Fatalf("Runde %d:\n%s\nerwartet:\n%s", runde, got, want)
		}
	}
}

func TestHiddenTopSchneidetBeiGleichstandAlphabetisch(t *testing.T) {
	for runde := 0; runde < 30; runde++ {
		if got := Top("rot gelb blau grün lila weiß schwarz", 3); got != "blau: 1\ngelb: 1\ngrün: 1\n" {
			t.Fatalf("Runde %d: %q", runde, got)
		}
	}
}

func TestHiddenAbsteigendOhneGleichstand(t *testing.T) {
	got := Rangliste("c b c a c b")
	if len(got) != 3 || got[0] != (Eintrag{"c", 3}) || got[1] != (Eintrag{"b", 2}) || got[2] != (Eintrag{"a", 1}) {
		t.Fatalf("%v", got)
	}
}
