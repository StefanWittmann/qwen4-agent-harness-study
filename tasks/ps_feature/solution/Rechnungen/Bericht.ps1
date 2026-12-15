# Auswertungen über alle Rechnungen.

function Get-Kundenbericht {
    <#
    Eine Zeile je Kunde: Kunde, Anzahl, Netto, Brutto (Summen auf zwei Nachkommastellen).
    Sortiert nach Brutto absteigend, bei Gleichstand nach Kundenname aufsteigend.
    Mit -MitOffen kommt am Ende die Spalte Offen (Brutto der unbezahlten Rechnungen) dazu.
    #>
    param([Parameter(Mandatory)][object[]]$Rechnungen, [switch]$MitOffen)
    $zeilen = foreach ($g in ($Rechnungen | Group-Object Kunde)) {
        $z = [ordered]@{
            Kunde  = $g.Name
            Anzahl = $g.Count
            Netto  = [math]::Round(($g.Group | Measure-Object Netto -Sum).Sum, 2)
            Brutto = [math]::Round(($g.Group | Measure-Object Brutto -Sum).Sum, 2)
        }
        if ($MitOffen) {
            $offen = @($g.Group | Where-Object { $null -eq $_.Bezahlt })
            $summe = if ($offen.Count) { ($offen | Measure-Object Brutto -Sum).Sum } else { 0 }
            $z.Offen = [math]::Round([decimal]$summe, 2)
        }
        [pscustomobject]$z
    }
    $zeilen | Sort-Object @{ Expression = 'Brutto'; Descending = $true }, @{ Expression = 'Kunde'; Descending = $false }
}
