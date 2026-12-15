# Auswertungen über alle Rechnungen.

function Get-Kundenbericht {
    <#
    Eine Zeile je Kunde: Kunde, Anzahl, Netto, Brutto (Summen auf zwei Nachkommastellen).
    Sortiert nach Brutto absteigend, bei Gleichstand nach Kundenname aufsteigend.
    #>
    param([Parameter(Mandatory)][object[]]$Rechnungen)
    $zeilen = foreach ($g in ($Rechnungen | Group-Object Kunde)) {
        [pscustomobject]@{
            Kunde  = $g.Name
            Anzahl = $g.Count
            Netto  = [math]::Round(($g.Group | Measure-Object Netto -Sum).Sum, 2)
            Brutto = [math]::Round(($g.Group | Measure-Object Brutto -Sum).Sum, 2)
        }
    }
    $zeilen | Sort-Object @{ Expression = 'Brutto'; Descending = $true }, @{ Expression = 'Kunde'; Descending = $false }
}
