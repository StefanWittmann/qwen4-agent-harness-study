package woerter

import "testing"

func TestRanglisteAbsteigend(t *testing.T) {
	got := Rangliste("Der Hund, der Ball. Der Hund!")
	want := []Eintrag{{"der", 3}, {"hund", 2}, {"ball", 1}}
	if len(got) != len(want) {
		t.Fatalf("%v", got)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("Platz %d: %v, erwartet %v (ganze Liste %v)", i+1, got[i], want[i], got)
		}
	}
}

func TestTop(t *testing.T) {
	if got := Top("a a a b b c", 2); got != "a: 3\nb: 2\n" {
		t.Fatalf("%q", got)
	}
}

func TestLeererText(t *testing.T) {
	if got := Rangliste("  ... "); len(got) != 0 {
		t.Fatalf("%v", got)
	}
}
