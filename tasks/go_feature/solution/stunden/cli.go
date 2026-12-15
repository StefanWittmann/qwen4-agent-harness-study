package stunden

import (
	"flag"
	"fmt"
	"io"
	"math"
	"strconv"
	"strings"
)

// Lauf ist der Einstieg der Kommandozeile: liest die Schichtliste von in und schreibt die Tabelle nach out.
// Option -soll <Stunden>: Wochensoll als Dezimalzahl, zeigt die Spalte Ueberstunden.
func Lauf(args []string, in io.Reader, out io.Writer) error {
	fs := flag.NewFlagSet("stunden", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	soll := fs.String("soll", "0", "Wochensoll in Stunden")
	if err := fs.Parse(args); err != nil {
		return err
	}
	stunden, err := strconv.ParseFloat(strings.Replace(strings.TrimSpace(*soll), ",", ".", 1), 64)
	if err != nil || stunden < 0 || math.IsNaN(stunden) || math.IsInf(stunden, 0) {
		return fmt.Errorf("ungültiger Wert für -soll: %q", *soll)
	}
	opt := Optionen{SollMinutenProWoche: int(math.Round(stunden * 60))}
	schichten, err := Lesen(in)
	if err != nil {
		return err
	}
	zeilen, err := AuswertenMit(schichten, opt)
	if err != nil {
		return err
	}
	_, err = fmt.Fprint(out, TabelleMit(zeilen, opt))
	return err
}
