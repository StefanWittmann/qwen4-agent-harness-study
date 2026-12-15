# Haushaltsbuch: eine CSV mit Semikolon und den Spalten Datum (yyyy-MM-dd);Kategorie;Cent. Beträge sind ganze Cent.
# Laden: . ./Ausgaben/Ausgaben.ps1

function Import-Ausgaben {
    <# Liest die CSV und gibt je Buchung ein Objekt mit Datum ([datetime]), Kategorie und Cent ([int]) zurück. #>
    param([Parameter(Mandatory)][string]$Pfad)
    Import-Csv -Path $Pfad -Delimiter ';' | ForEach-Object {
        [pscustomobject]@{
            Datum     = [datetime]::ParseExact($_.Datum, 'yyyy-MM-dd', [cultureinfo]::InvariantCulture)
            Kategorie = $_.Kategorie
            Cent      = [int]$_.Cent
        }
    }
}

function Get-Kategoriesummen {
    <# Je Kategorie (alphabetisch) die Summe in Cent. #>
    param([object[]]$Ausgaben)
    $Ausgaben | Group-Object Kategorie | Sort-Object Name | ForEach-Object {
        [pscustomobject]@{ Kategorie = $_.Name; Cent = [int]($_.Group | Measure-Object Cent -Sum).Sum }
    }
}

function Get-Monatsbericht {
    <# Ein Objekt mit Monat, Anzahl und Cent (Summe) für den Monat 'yyyy-MM'; ohne Buchungen Anzahl 0 und Cent 0. #>
    param([Parameter(Mandatory)][string]$Pfad, [Parameter(Mandatory)][string]$Monat)
    $anzahl = 0
    $cent = 0
    foreach ($a in Import-Ausgaben -Pfad $Pfad) {
        if ($a.Datum.ToString('yyyy-MM') -eq $Monat) {
            $anzahl++
            $cent += $a.Cent
        }
    }
    [pscustomobject]@{ Monat = $Monat; Anzahl = $anzahl; Cent = $cent }
}
