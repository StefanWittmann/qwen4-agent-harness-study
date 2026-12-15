package stunden

import (
	"strings"
	"testing"
)

func lesen(t *testing.T, zeilen ...string) []Schicht {
	t.Helper()
	s, err := Lesen(strings.NewReader(strings.Join(zeilen, "\n")))
	if err != nil {
		t.Fatal(err)
	}
	return s
}

// Anna: 5 x 8:00 netto in Woche 10 plus Samstag 4:00 = 44:00. Bernd: Woche 10 3 x 10:00, Woche 11 5 x 10:00.
func firma(t *testing.T) []Schicht {
	return lesen(t,
		"Anna;2024-03-04;08:00;17:00;60", "Anna;2024-03-05;08:00;17:00;60", "Anna;2024-03-06;08:00;17:00;60",
		"Anna;2024-03-07;08:00;17:00;60", "Anna;2024-03-08;08:00;17:00;60", "Anna;2024-03-09;08:00;12:00;0",
		"Anna;2024-03-11;08:00;17:00;60",
		"Bernd;2024-03-04;08:00;19:00;60", "Bernd;2024-03-05;08:00;19:00;60", "Bernd;2024-03-06;08:00;19:00;60",
		"Bernd;2024-03-11;08:00;19:00;60", "Bernd;2024-03-12;08:00;19:00;60", "Bernd;2024-03-13;08:00;19:00;60",
		"Bernd;2024-03-14;08:00;19:00;60", "Bernd;2024-03-15;08:00;19:00;60")
}

func ueber(t *testing.T, s []Schicht, soll int) map[string]int {
	t.Helper()
	z, err := AuswertenMit(s, Optionen{SollMinutenProWoche: soll})
	if err != nil {
		t.Fatal(err)
	}
	m := map[string]int{}
	for _, x := range z {
		m[x.Name] = x.Ueberstunden
	}
	return m
}

func TestHiddenUeberstundenEinzelneWoche(t *testing.T) {
	if m := ueber(t, firma(t), 2400); m["Anna"] != 240 {
		t.Fatalf("Anna %d, erwartet 240", m["Anna"])
	}
}

func TestHiddenWochenWerdenEinzelnGerechnet(t *testing.T) {
	if m := ueber(t, firma(t), 2400); m["Bernd"] != 600 {
		t.Fatalf("Bernd %d, erwartet 600 (Minus der ersten Woche gleicht nichts aus)", m["Bernd"])
	}
}

func TestHiddenGenauSollKeineUeberstunden(t *testing.T) {
	s := lesen(t, "Eva;2024-03-04;08:00;16:00;0", "Eva;2024-03-05;08:00;16:00;0")
	if m := ueber(t, s, 960); m["Eva"] != 0 {
		t.Fatalf("%d", m["Eva"])
	}
	if m := ueber(t, s, 959); m["Eva"] != 1 {
		t.Fatalf("%d", m["Eva"])
	}
}

func TestHiddenSollNullWieAuswerten(t *testing.T) {
	s := firma(t)
	z, err := AuswertenMit(s, Optionen{})
	if err != nil {
		t.Fatal(err)
	}
	alt := Auswerten(s)
	if len(z) != len(alt) {
		t.Fatalf("%v gegen %v", z, alt)
	}
	for i := range z {
		if z[i] != alt[i] || z[i].Ueberstunden != 0 {
			t.Fatalf("%+v gegen %+v", z[i], alt[i])
		}
	}
}

func TestHiddenAuswertenHatKeineUeberstunden(t *testing.T) {
	for _, z := range Auswerten(firma(t)) {
		if z.Ueberstunden != 0 {
			t.Fatalf("%+v", z)
		}
	}
}

func TestHiddenNegativesSollIstFehler(t *testing.T) {
	z, err := AuswertenMit(firma(t), Optionen{SollMinutenProWoche: -1})
	if err == nil || z != nil {
		t.Fatalf("%v %v", z, err)
	}
}

func TestHiddenJahreswechselIsoWoche(t *testing.T) {
	s := lesen(t, "Cara;2024-12-27;08:00;18:00;0", "Cara;2024-12-30;08:00;18:00;0", "Cara;2025-01-02;08:00;18:00;0")
	// 27.12. ist Woche 52/2024 (600), 30.12. und 02.01. beide Woche 1/2025 (1200).
	if m := ueber(t, s, 1000); m["Cara"] != 200 {
		t.Fatalf("Cara %d, erwartet 200", m["Cara"])
	}
	if m := ueber(t, s, 1200); m["Cara"] != 0 {
		t.Fatalf("Cara %d, erwartet 0", m["Cara"])
	}
}

func TestHiddenNachtschichtZaehltInWocheDesBeginns(t *testing.T) {
	s := lesen(t, "Dora;2024-03-09;08:00;12:00;0", "Dora;2024-03-10;22:00;06:00;0", "Dora;2024-03-11;08:00;16:00;0")
	if m := ueber(t, s, 600); m["Dora"] != 120 {
		t.Fatalf("Dora %d, erwartet 120", m["Dora"])
	}
}

func TestHiddenPauseZaehltNichtMit(t *testing.T) {
	s := lesen(t, "Eli;2024-03-04;08:00;18:00;120")
	if m := ueber(t, s, 480); m["Eli"] != 0 {
		t.Fatalf("%d", m["Eli"])
	}
	if m := ueber(t, s, 400); m["Eli"] != 80 {
		t.Fatalf("%d", m["Eli"])
	}
}

func TestHiddenSonntagUndMontagGetrennt(t *testing.T) {
	s := lesen(t, "Finn;2024-03-10;08:00;16:00;0", "Finn;2024-03-11;08:00;16:00;0")
	if m := ueber(t, s, 480); m["Finn"] != 0 {
		t.Fatalf("Sonntag und Montag liegen in verschiedenen Wochen: %d", m["Finn"])
	}
}

func TestHiddenTabelleMitUeberstundenSpalte(t *testing.T) {
	opt := Optionen{SollMinutenProWoche: 2400}
	z, _ := AuswertenMit(firma(t), opt)
	want := "Name    Schichten  Stunden  Ueberstunden\n" +
		"Anna            7    52:00          4:00\n" +
		"Bernd           8    80:00         10:00\n" +
		"Gesamt         15   132:00         14:00\n"
	if got := TabelleMit(z, opt); got != want {
		t.Fatalf("\n%s\nerwartet\n%s", got, want)
	}
}

func TestHiddenTabelleMitSollNullGleichTabelle(t *testing.T) {
	z := Auswerten(firma(t))
	if TabelleMit(z, Optionen{}) != Tabelle(z) {
		t.Fatalf("\n%s\n%s", TabelleMit(z, Optionen{}), Tabelle(z))
	}
}

func TestHiddenTabelleNullUeberstundenAlsNull(t *testing.T) {
	opt := Optionen{SollMinutenProWoche: 6000}
	z, _ := AuswertenMit(firma(t), opt)
	out := TabelleMit(z, opt)
	for _, zeile := range strings.Split(strings.TrimRight(out, "\n"), "\n")[1:] {
		if !strings.HasSuffix(zeile, "          0:00") {
			t.Errorf("Zeile %q endet nicht auf 0:00 in Spaltenbreite 12", zeile)
		}
		if strings.HasSuffix(zeile, " ") {
			t.Errorf("Leerzeichen am Zeilenende: %q", zeile)
		}
	}
}

func lauf(t *testing.T, daten string, args ...string) (string, error) {
	t.Helper()
	var out strings.Builder
	err := Lauf(args, strings.NewReader(daten), &out)
	return out.String(), err
}

const wochenDaten = "Gero;2024-03-04;08:00;16:00;0\nGero;2024-03-05;08:00;16:00;0\nGero;2024-03-06;08:00;16:00;0\n" +
	"Gero;2024-03-07;08:00;16:00;0\nGero;2024-03-08;08:00;16:00;0\nGero;2024-03-09;08:00;08:10;0\n"

func TestHiddenLaufSollMitKommaUndPunkt(t *testing.T) {
	for _, arg := range []string{"40", "40,0", "40.0"} {
		out, err := lauf(t, wochenDaten, "-soll", arg)
		if err != nil || !strings.Contains(out, "Ueberstunden") || !strings.Contains(out, "0:10") {
			t.Errorf("-soll %s: %v\n%s", arg, err, out)
		}
	}
}

func TestHiddenLaufSollHalbeStunden(t *testing.T) {
	// 37,5 h = 2250 min; Woche hat 2410 min -> 160 min = 2:40
	out, err := lauf(t, wochenDaten, "-soll", "37,5")
	if err != nil || !strings.HasSuffix(strings.Split(strings.TrimRight(out, "\n"), "\n")[1], "2:40") {
		t.Fatalf("%v\n%s", err, out)
	}
	out2, _ := lauf(t, wochenDaten, "-soll=37.5")
	if out2 != out {
		t.Fatalf("-soll=37.5 weicht ab:\n%s\n%s", out2, out)
	}
}

func TestHiddenLaufSollRundetAufMinuten(t *testing.T) {
	out, err := lauf(t, "Hans;2024-03-04;08:00;16:00;0\n", "-soll", "0,01")
	if err != nil || !strings.Contains(out, "7:59") {
		t.Fatalf("%v\n%s", err, out)
	}
}

func TestHiddenLaufOhneOptionWieBisher(t *testing.T) {
	out, err := lauf(t, wochenDaten)
	s, _ := Lesen(strings.NewReader(wochenDaten))
	if err != nil || out != Tabelle(Auswerten(s)) || strings.Contains(out, "Ueberstunden") {
		t.Fatalf("%v\n%s", err, out)
	}
	out0, err := lauf(t, wochenDaten, "-soll", "0")
	if err != nil || out0 != out {
		t.Fatalf("-soll 0: %v\n%s", err, out0)
	}
}

func TestHiddenLaufUngueltigesSoll(t *testing.T) {
	for _, arg := range []string{"-1", "abc", "", "NaN", "Inf"} {
		out, err := lauf(t, wochenDaten, "-soll", arg)
		if err == nil || !strings.Contains(err.Error(), "soll") || out != "" {
			t.Errorf("-soll %q: err=%v out=%q", arg, err, out)
		}
	}
}
