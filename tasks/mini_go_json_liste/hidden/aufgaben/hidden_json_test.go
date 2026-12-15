package aufgaben

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func laufJSON(t *testing.T, eingabe string) string {
	t.Helper()
	var out bytes.Buffer
	if err := Lauf([]string{"-json"}, strings.NewReader(eingabe), &out); err != nil {
		t.Fatalf("Lauf -json: %v", err)
	}
	return out.String()
}

func TestHiddenJSONOffene(t *testing.T) {
	got := laufJSON(t, "2;Einkaufen\n1;Arzt\n3;Rad;x\n")
	var liste []map[string]any
	if err := json.Unmarshal([]byte(got), &liste); err != nil {
		t.Fatalf("kein JSON: %v\n%s", err, got)
	}
	if len(liste) != 2 || liste[0]["titel"] != "Arzt" || liste[0]["prio"] != 1.0 || liste[0]["erledigt"] != false ||
		liste[1]["titel"] != "Einkaufen" {
		t.Fatalf("%v", liste)
	}
	if !strings.HasSuffix(got, "]\n") {
		t.Fatalf("Zeilenumbruch am Ende fehlt: %q", got)
	}
}

func TestHiddenJSONAllesErledigtIstLeeresArray(t *testing.T) {
	if got := strings.TrimSpace(laufJSON(t, "1;Steuer;x\n2;Rad;x\n")); got != "[]" {
		t.Fatalf("erwartet [], bekommen %q", got)
	}
}

func TestHiddenJSONLeereEingabeIstLeeresArray(t *testing.T) {
	if got := strings.TrimSpace(laufJSON(t, "")); got != "[]" {
		t.Fatalf("erwartet [], bekommen %q", got)
	}
}

func TestHiddenOhneOptionUnveraendert(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf(nil, strings.NewReader("1;Steuer;x\n"), &out); err != nil || out.String() != "keine offenen Aufgaben\n" {
		t.Fatalf("%q %v", out.String(), err)
	}
}
