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
func Lauf(args []string, in io.Reader, out io.Writer) error {
	fs := flag.NewFlagSet("protokoll", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	stufe := fs.String("stufe", "ERROR", "INFO, WARN oder ERROR")
	if err := fs.Parse(args); err != nil {
		return err
	}
	if !stufen[*stufe] {
		return fmt.Errorf("ungültige Stufe %q", *stufe)
	}
	sc := bufio.NewScanner(in)
	for sc.Scan() {
		felder := strings.Fields(sc.Text())
		if len(felder) >= 3 && felder[2] == *stufe {
			if _, err := fmt.Fprintln(out, sc.Text()); err != nil {
				return err
			}
		}
	}
	return sc.Err()
}
