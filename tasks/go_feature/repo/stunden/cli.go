package stunden

import (
	"flag"
	"fmt"
	"io"
)

// Lauf ist der Einstieg der Kommandozeile: liest die Schichtliste von in und schreibt die Tabelle nach out.
// Bisher gibt es keine Optionen.
func Lauf(args []string, in io.Reader, out io.Writer) error {
	fs := flag.NewFlagSet("stunden", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	if err := fs.Parse(args); err != nil {
		return err
	}
	schichten, err := Lesen(in)
	if err != nil {
		return err
	}
	_, err = fmt.Fprint(out, Tabelle(Auswerten(schichten)))
	return err
}
