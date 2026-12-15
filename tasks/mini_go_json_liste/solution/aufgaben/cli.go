package aufgaben

import (
	"encoding/json"
	"flag"
	"fmt"
	"io"
)

// Lauf ist der Einstieg der Kommandozeile: liest die Liste von in und schreibt die offenen Aufgaben nach out.
// Mit -json kommen sie als JSON-Array, auch wenn keine offen ist ("[]").
func Lauf(args []string, in io.Reader, out io.Writer) error {
	fs := flag.NewFlagSet("aufgaben", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	alsJSON := fs.Bool("json", false, "offene Aufgaben als JSON-Array ausgeben")
	if err := fs.Parse(args); err != nil {
		return err
	}
	liste, err := Lesen(in)
	if err != nil {
		return err
	}
	offen := Offene(liste)
	if *alsJSON {
		if offen == nil {
			offen = []Aufgabe{}
		}
		return json.NewEncoder(out).Encode(offen)
	}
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
