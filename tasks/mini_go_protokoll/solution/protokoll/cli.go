// Package protokoll filtert Protokollzeilen der Form "2026-03-02 10:15 ERROR Platte voll".
package protokoll

import (
	"bufio"
	"flag"
	"fmt"
	"io"
	"strings"
)

var stufen = map[string]bool{"INFO": true, "WARN": true, "ERROR": true}

// Lauf ist der Einstieg der Kommandozeile: liest Zeilen von in und schreibt die Zeilen der gewählten Stufe nach out.
// Ungültige Optionen oder Werte sind ein Fehler; dann wird nichts ausgegeben und das Programm endet mit Exit-Code 1.
// -n N begrenzt die Ausgabe auf die ersten N Treffer; N muss mindestens 1 sein.
func Lauf(args []string, in io.Reader, out io.Writer) error {
	fs := flag.NewFlagSet("protokoll", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	stufe := fs.String("stufe", "ERROR", "INFO, WARN oder ERROR")
	anzahl := fs.Int("n", -1, "höchstens N Treffer")
	if err := fs.Parse(args); err != nil {
		return err
	}
	if !stufen[*stufe] {
		return fmt.Errorf("ungültige Stufe %q", *stufe)
	}
	begrenzt := false
	fs.Visit(func(f *flag.Flag) { begrenzt = begrenzt || f.Name == "n" })
	if begrenzt && *anzahl < 1 {
		return fmt.Errorf("ungültige Anzahl %d: -n braucht eine positive ganze Zahl", *anzahl)
	}
	sc := bufio.NewScanner(in)
	for treffer := 0; sc.Scan() && (!begrenzt || treffer < *anzahl); {
		felder := strings.Fields(sc.Text())
		if len(felder) >= 3 && felder[2] == *stufe {
			treffer++
			if _, err := fmt.Fprintln(out, sc.Text()); err != nil {
				return err
			}
		}
	}
	return sc.Err()
}
