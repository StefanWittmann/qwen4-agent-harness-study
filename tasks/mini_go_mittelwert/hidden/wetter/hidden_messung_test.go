package wetter

import "testing"

func TestHiddenMittelNegativHalb(t *testing.T) {
	cases := []struct {
		werte []int
		want  int
	}{{[]int{-100, -125}, -113}, {[]int{-1, -2}, -2}, {[]int{-5, 0}, -3}}
	for _, c := range cases {
		if got, _ := Mittel(c.werte); got != c.want {
			t.Errorf("Mittel(%v) = %d, erwartet %d", c.werte, got, c.want)
		}
	}
}

func TestHiddenMittelNegativDrittel(t *testing.T) {
	cases := []struct {
		werte []int
		want  int
	}{{[]int{-2, -3, -3}, -3}, {[]int{-2, -2, -3}, -2}, {[]int{-30, -31, -31}, -31}}
	for _, c := range cases {
		if got, _ := Mittel(c.werte); got != c.want {
			t.Errorf("Mittel(%v) = %d, erwartet %d", c.werte, got, c.want)
		}
	}
}

func TestHiddenMittelSpiegelbildlich(t *testing.T) {
	for _, werte := range [][]int{{1, 2}, {7, 8, 8}, {3}, {10, 11, 11, 12}, {0, 0, 1}, {33, 34}} {
		neg := make([]int, len(werte))
		for i, w := range werte {
			neg[i] = -w
		}
		a, _ := Mittel(werte)
		b, _ := Mittel(neg)
		if a != -b {
			t.Errorf("%v: %d, negiert %d", werte, a, b)
		}
	}
}

func TestHiddenMittelGemischt(t *testing.T) {
	if got, _ := Mittel([]int{-50, 45}); got != -3 {
		t.Fatalf("Mittel(-50, 45) = %d, erwartet -3 (-2,5 von null weg)", got)
	}
	if got, _ := Mittel([]int{-40, 45}); got != 3 {
		t.Fatalf("Mittel(-40, 45) = %d, erwartet 3", got)
	}
}

func TestHiddenMittelPositiv(t *testing.T) {
	if got, _ := Mittel([]int{1, 2}); got != 2 {
		t.Fatalf("Mittel(1, 2) = %d, erwartet 2", got)
	}
	if got, _ := Mittel([]int{7}); got != 7 {
		t.Fatalf("Mittel(7) = %d", got)
	}
}
