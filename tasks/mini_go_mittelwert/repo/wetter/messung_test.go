package wetter

import "testing"

func TestMittelGanz(t *testing.T) {
	if got, err := Mittel([]int{100, 200, 300}); err != nil || got != 200 {
		t.Fatalf("Mittel = %d, %v; erwartet 200", got, err)
	}
}

func TestMittelRundetHalbeAuf(t *testing.T) {
	if got, _ := Mittel([]int{100, 125}); got != 113 {
		t.Fatalf("Mittel(100, 125) = %d, erwartet 113 (112,5 aufgerundet)", got)
	}
	if got, _ := Mittel([]int{10, 10, 11}); got != 10 {
		t.Fatalf("Mittel(10, 10, 11) = %d, erwartet 10", got)
	}
}

func TestMittelLeer(t *testing.T) {
	if _, err := Mittel(nil); err != ErrLeer {
		t.Fatalf("Fehler %v, erwartet ErrLeer", err)
	}
}

func TestText(t *testing.T) {
	cases := map[int]string{-35: "-3,5 °C", 120: "12,0 °C", 0: "0,0 °C", -5: "-0,5 °C"}
	for z, want := range cases {
		if got := Text(z); got != want {
			t.Errorf("Text(%d) = %q, erwartet %q", z, got, want)
		}
	}
}
