// Package wetter wertet Temperaturmessungen aus. Temperaturen sind ganze Zehntelgrad: -35 bedeutet -3,5 °C.
package wetter

import (
	"errors"
	"fmt"
)

// ErrLeer meldet, dass keine Messwerte vorliegen.
var ErrLeer = errors.New("keine Messwerte")

// Mittel gibt den Durchschnitt der Werte in Zehntelgrad zurück, kaufmännisch auf ganze Zehntel gerundet:
// Ab einem halben Zehntel wird von null weg gerundet (12,5 -> 13 und -12,5 -> -13). Das Ergebnis ist
// spiegelbildlich: Werden alle Werte negiert, ist auch der Durchschnitt genau negiert.
func Mittel(werte []int) (int, error) {
	if len(werte) == 0 {
		return 0, ErrLeer
	}
	summe := 0
	for _, w := range werte {
		summe += w
	}
	n := len(werte)
	if summe < 0 {
		return (summe - n/2) / n, nil
	}
	return (summe + n/2) / n, nil
}

// Text formatiert einen Wert in Zehntelgrad deutsch, etwa "-3,5 °C" oder "12,0 °C".
func Text(z int) string {
	vorzeichen := ""
	if z < 0 {
		vorzeichen, z = "-", -z
	}
	return fmt.Sprintf("%s%d,%d °C", vorzeichen, z/10, z%10)
}
