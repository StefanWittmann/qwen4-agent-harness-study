# CSV-Import. Spalten (Semikolon): Nummer;Kunde;Netto;Satz;Faellig;Bezahlt. Zahlen mit Punkt als Dezimaltrenner.

function Import-Rechnungen {
    param([Parameter(Mandatory)][string]$Pfad)
    $ci = [cultureinfo]::InvariantCulture
    foreach ($z in Import-Csv -Path $Pfad -Delimiter ';') {
        New-Rechnung -Nummer $z.Nummer -Kunde $z.Kunde -Netto ([decimal]::Parse($z.Netto, $ci)) `
            -Satz ([decimal]::Parse($z.Satz, $ci)) -Faellig $z.Faellig -Bezahlt $z.Bezahlt
    }
}
