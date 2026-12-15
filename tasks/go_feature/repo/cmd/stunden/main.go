// Kommando stunden: liest eine Schichtliste von der Standardeingabe und druckt die Stundentabelle.
package main

import (
	"fmt"
	"os"

	"stundenzettel/stunden"
)

func main() {
	if err := stunden.Lauf(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "Fehler:", err)
		os.Exit(1)
	}
}
