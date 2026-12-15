# Mahnwesen: überfällige, unbezahlte Rechnungen mit Stufe, Gebühr und Verzugszinsen (siehe SPEC.md).

function Get-Mahnliste {
    param(
        [Parameter(Mandatory)][AllowEmptyCollection()][object[]]$Rechnungen,
        [Parameter(Mandatory)][datetime]$Stichtag
    )
    $gebuehren = @{ 1 = [decimal]0; 2 = [decimal]5; 3 = [decimal]10 }
    $zeilen = foreach ($r in $Rechnungen) {
        if ($null -ne $r.Bezahlt) { continue }
        $tage = [int]($Stichtag.Date - $r.Faellig.Date).TotalDays
        if ($tage -lt 1) { continue }
        $stufe = if ($tage -le 14) { 1 } elseif ($tage -le 30) { 2 } else { 3 }
        $brutto = [decimal]$r.Brutto
        $zins = [math]::Round($brutto * [decimal]0.05 * $tage / 365, 2, [MidpointRounding]::AwayFromZero)
        [pscustomobject]@{
            Nummer           = $r.Nummer
            Kunde            = $r.Kunde
            Brutto           = $brutto
            TageUeberfaellig = $tage
            Mahnstufe        = $stufe
            Mahngebuehr      = $gebuehren[$stufe]
            Verzugszinsen    = $zins
            Forderung        = $brutto + $gebuehren[$stufe] + $zins
        }
    }
    $zeilen | Sort-Object @{ Expression = 'TageUeberfaellig'; Descending = $true }, @{ Expression = 'Nummer'; Descending = $false }
}
