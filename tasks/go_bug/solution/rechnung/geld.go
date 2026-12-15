// Package rechnung berechnet Rechnungen und Gutschriften in ganzen Cent.
package rechnung

import (
	"fmt"
	"strings"
)

// Cent ist ein Geldbetrag in Cent. Gutschriften und Rabattzeilen sind negativ.
type Cent int64

// Prozent berechnet bp Basispunkte (100 bp = 1 %, 1900 bp = 19 %) von c.
//
// Es wird kaufmännisch auf ganze Cent gerundet: Ein halber Cent wird immer von null weg gerundet,
// bei positiven wie bei negativen Beträgen. Der Betrag von Prozent(-c, bp) ist also immer gleich
// dem von Prozent(c, bp).
func Prozent(c Cent, bp int64) Cent {
	n := int64(c) * bp
	if n < 0 {
		return -Cent((-n + 5000) / 10000)
	}
	return Cent((n + 5000) / 10000)
}

// String formatiert den Betrag deutsch: "1.234,50 EUR", negativ als "-12,05 EUR".
func (c Cent) String() string {
	v := int64(c)
	vorzeichen := ""
	if v < 0 {
		vorzeichen = "-"
		v = -v
	}
	euro := fmt.Sprint(v / 100)
	var gruppen []string
	for len(euro) > 3 {
		gruppen = append([]string{euro[len(euro)-3:]}, gruppen...)
		euro = euro[:len(euro)-3]
	}
	gruppen = append([]string{euro}, gruppen...)
	return fmt.Sprintf("%s%s,%02d EUR", vorzeichen, strings.Join(gruppen, "."), v%100)
}
