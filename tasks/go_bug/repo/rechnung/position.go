package rechnung

// Position ist eine Rechnungszeile.
type Position struct {
	Text     string
	Menge    int64 // Stückzahl, immer positiv
	Einzel   Cent  // Nettopreis je Stück; bei Gutschriftzeilen negativ
	RabattBP int64 // Zeilenrabatt in Basispunkten, 1000 = 10 %
	SteuerBP int64 // Steuersatz in Basispunkten: 1900 = 19 %, 700 = 7 %, 0 = steuerfrei
}

// Brutto ist der Zeilenwert vor Rabatt (Menge mal Einzelpreis).
func (p Position) Brutto() Cent {
	return Cent(p.Menge) * p.Einzel
}

// Rabatt ist der Rabattbetrag der Zeile, immer mit dem Vorzeichen des Zeilenwerts.
func (p Position) Rabatt() Cent {
	return Prozent(p.Brutto(), p.RabattBP)
}

// Netto ist der Zeilenwert nach Rabatt.
func (p Position) Netto() Cent {
	return p.Brutto() - p.Rabatt()
}
