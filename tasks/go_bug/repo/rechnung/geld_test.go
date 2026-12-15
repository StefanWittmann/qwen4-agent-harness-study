package rechnung

import "testing"

func TestProzentPositiv(t *testing.T) {
	if got := Prozent(10000, 1900); got != 1900 {
		t.Fatalf("19%% von 100,00 = %d", got)
	}
	if got := Prozent(250, 1900); got != 48 {
		t.Fatalf("19%% von 2,50 = %d, erwartet 48", got)
	}
}

func TestCentString(t *testing.T) {
	cases := map[Cent]string{0: "0,00 EUR", 5: "0,05 EUR", 123456: "1.234,56 EUR", -1205: "-12,05 EUR"}
	for c, want := range cases {
		if got := c.String(); got != want {
			t.Errorf("%d: %q, erwartet %q", int64(c), got, want)
		}
	}
}
