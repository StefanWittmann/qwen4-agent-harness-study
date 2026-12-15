package aufgaben

import (
	"bytes"
	"strings"
	"testing"
)

func lauf(t *testing.T, eingabe string, args ...string) string {
	t.Helper()
	var out bytes.Buffer
	if err := Lauf(args, strings.NewReader(eingabe), &out); err != nil {
		t.Fatalf("Lauf: %v", err)
	}
	return out.String()
}

func TestLesenUndOffene(t *testing.T) {
	liste, err := Lesen(strings.NewReader("2;Einkaufen\n1;Steuer;x\n\n1;Arzt\n"))
	if err != nil || len(liste) != 3 {
		t.Fatalf("%v %v", liste, err)
	}
	offen := Offene(liste)
	if len(offen) != 2 || offen[0].Titel != "Arzt" || offen[1].Titel != "Einkaufen" {
		t.Fatalf("%v", offen)
	}
}

func TestLesenFehler(t *testing.T) {
	if _, err := Lesen(strings.NewReader("hoch;Arzt\n")); err == nil {
		t.Fatal("Fehler erwartet")
	}
}

func TestLaufText(t *testing.T) {
	if got := lauf(t, "2;Einkaufen\n1;Arzt\n3;Rad;x\n"); got != "[1] Arzt\n[2] Einkaufen\n" {
		t.Fatalf("%q", got)
	}
}

func TestLaufTextNichtsOffen(t *testing.T) {
	if got := lauf(t, "1;Steuer;x\n"); got != "keine offenen Aufgaben\n" {
		t.Fatalf("%q", got)
	}
}
