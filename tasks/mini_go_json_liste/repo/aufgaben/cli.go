package aufgaben

import (
	"flag"
	"fmt"
	"io"
)

// Lauf ist der Einstieg der Kommandozeile: liest die Liste von in und schreibt die offenen Aufgaben nach out.
func Lauf(args []string, in io.Reader, out io.Writer) error {
	fs := flag.NewFlagSet("aufgaben", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	if err := fs.Parse(args); err != nil {
		return err
	}
	liste, err := Lesen(in)
	if err != nil {
		return err
	}
	offen := Offene(liste)
	if len(offen) == 0 {
		_, err = fmt.Fprintln(out, "keine offenen Aufgaben")
		return err
	}
	for _, a := range offen {
		if _, err = fmt.Fprintf(out, "[%d] %s\n", a.Prio, a.Titel); err != nil {
			return err
		}
	}
	return nil
}
