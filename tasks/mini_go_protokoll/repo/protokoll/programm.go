package protokoll

import (
	"fmt"
	"os"
)

// Main ist das, was ein Programm in cmd/ aufruft: Fehler gehen nach stderr, Exit-Code 1.
func Main() {
	if err := Lauf(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "protokoll:", err)
		os.Exit(1)
	}
}
