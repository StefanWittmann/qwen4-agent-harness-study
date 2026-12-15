// Package stunden wertet Schichtlisten (CSV) aus und druckt eine Stundentabelle je Person.
package stunden

import (
	"bufio"
	"fmt"
	"io"
	"strconv"
	"strings"
	"time"
)

// Schicht ist ein Arbeitseinsatz. Datum ist der Tag des Beginns.
type Schicht struct {
	Name         string
	Datum        time.Time
	Minuten      int // Dauer ohne Pause; endet eine Schicht vor ihrem Beginn, geht sie über Mitternacht
	PauseMinuten int
}

// Netto sind die bezahlten Minuten: Dauer minus Pause, nie negativ.
func (s Schicht) Netto() int {
	if s.Minuten-s.PauseMinuten < 0 {
		return 0
	}
	return s.Minuten - s.PauseMinuten
}

func uhrzeit(text string) (int, error) {
	var h, m int
	if _, err := fmt.Sscanf(text, "%d:%d", &h, &m); err != nil || h < 0 || h > 23 || m < 0 || m > 59 {
		return 0, fmt.Errorf("ungültige Uhrzeit %q", text)
	}
	return h*60 + m, nil
}

// Lesen liest Zeilen der Form "Name;2024-03-04;08:00;16:30;30" (Name;Datum;Von;Bis;Pause in Minuten).
// Leere Zeilen und Zeilen, die mit # beginnen, werden übersprungen.
func Lesen(r io.Reader) ([]Schicht, error) {
	var out []Schicht
	sc := bufio.NewScanner(r)
	for n := 1; sc.Scan(); n++ {
		zeile := strings.TrimSpace(sc.Text())
		if zeile == "" || strings.HasPrefix(zeile, "#") {
			continue
		}
		f := strings.Split(zeile, ";")
		if len(f) != 5 {
			return nil, fmt.Errorf("Zeile %d: 5 Felder erwartet, %d gefunden", n, len(f))
		}
		datum, err := time.Parse("2006-01-02", strings.TrimSpace(f[1]))
		if err != nil {
			return nil, fmt.Errorf("Zeile %d: ungültiges Datum %q", n, f[1])
		}
		von, err := uhrzeit(strings.TrimSpace(f[2]))
		if err != nil {
			return nil, fmt.Errorf("Zeile %d: %v", n, err)
		}
		bis, err := uhrzeit(strings.TrimSpace(f[3]))
		if err != nil {
			return nil, fmt.Errorf("Zeile %d: %v", n, err)
		}
		pause, err := strconv.Atoi(strings.TrimSpace(f[4]))
		if err != nil || pause < 0 {
			return nil, fmt.Errorf("Zeile %d: ungültige Pause %q", n, f[4])
		}
		dauer := bis - von
		if dauer <= 0 {
			dauer += 24 * 60
		}
		out = append(out, Schicht{Name: strings.TrimSpace(f[0]), Datum: datum, Minuten: dauer, PauseMinuten: pause})
	}
	return out, sc.Err()
}
