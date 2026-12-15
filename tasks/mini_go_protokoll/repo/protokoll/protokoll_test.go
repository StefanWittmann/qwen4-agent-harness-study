package protokoll

import (
	"bytes"
	"strings"
	"testing"
)

const beispiel = `2026-03-02 10:00 INFO Start
2026-03-02 10:01 ERROR Platte voll
2026-03-02 10:02 WARN Langsam
2026-03-02 10:03 ERROR Netz weg
2026-03-02 10:04 ERROR Netz weg
`

func TestStandardIstError(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf(nil, strings.NewReader(beispiel), &out); err != nil {
		t.Fatal(err)
	}
	if strings.Count(out.String(), "ERROR") != 3 || strings.Contains(out.String(), "WARN") {
		t.Fatalf("%q", out.String())
	}
}

func TestStufeWarn(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf([]string{"-stufe", "WARN"}, strings.NewReader(beispiel), &out); err != nil {
		t.Fatal(err)
	}
	if out.String() != "2026-03-02 10:02 WARN Langsam\n" {
		t.Fatalf("%q", out.String())
	}
}

func TestUngueltigeStufe(t *testing.T) {
	var out bytes.Buffer
	if err := Lauf([]string{"-stufe", "DEBUG"}, strings.NewReader(beispiel), &out); err == nil {
		t.Fatal("Fehler erwartet")
	}
}
