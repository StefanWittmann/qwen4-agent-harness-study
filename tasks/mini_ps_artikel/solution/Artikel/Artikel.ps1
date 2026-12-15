# Artikelliste. Artikelnummern unterscheiden Groß- und Kleinschreibung: "AB-1" und "ab-1" sind zwei verschiedene
# Artikel, "Ab-1" gibt es nicht. Laden: . ./Artikel/Artikel.ps1

function Import-Artikel {
    <# Liest die CSV (Semikolon: Nummer;Name;Preis) und gibt Objekte mit Preis als [decimal] zurück. #>
    param([Parameter(Mandatory)][string]$Pfad)
    foreach ($z in Import-Csv -Path $Pfad -Delimiter ';') {
        [pscustomobject]@{ Nummer = $z.Nummer; Name = $z.Name; Preis = [decimal]::Parse($z.Preis, [cultureinfo]::InvariantCulture) }
    }
}

function Get-Artikel {
    <# Genau der Artikel mit dieser Nummer; ein Fehler, wenn es ihn nicht gibt. #>
    param([Parameter(Mandatory)][object[]]$Liste, [Parameter(Mandatory)][string]$Nummer)
    $treffer = $Liste | Where-Object { $_.Nummer -ceq $Nummer }
    if (-not $treffer) { throw "Artikel $Nummer nicht gefunden" }
    $treffer
}

function Get-Preis {
    <# Der Preis des Artikels als [decimal]. #>
    param([Parameter(Mandatory)][object[]]$Liste, [Parameter(Mandatory)][string]$Nummer)
    (Get-Artikel -Liste $Liste -Nummer $Nummer).Preis
}
