# Auswertung der Schichten.

function Import-Schichten {
    <# Liest eine CSV mit Semikolon (Name;Datum;Beginn;Ende;Pause). Eine leere Pause zählt als 0 Minuten. #>
    param([Parameter(Mandatory)][string]$Pfad)
    foreach ($z in Import-Csv -Path $Pfad -Delimiter ';') {
        $pause = if ([string]::IsNullOrWhiteSpace($z.Pause)) { 0 } else { [int]$z.Pause }
        New-Schicht -Name $z.Name -Datum $z.Datum -Beginn $z.Beginn -Ende $z.Ende -PauseMinuten $pause
    }
}

function Get-Wochenbericht {
    <#
    Eine Zeile je Mitarbeiter, alphabetisch nach Name sortiert:
      Name, Schichten (Anzahl), Stunden (Dezimalstunden als Zahl, zwei Nachkommastellen),
      Ueberstunden (Stunden über SollStunden, nie negativ).
    #>
    param(
        [Parameter(Mandatory)][object[]]$Schichten,
        [double]$SollStunden = 40
    )
    foreach ($g in ($Schichten | Group-Object Name | Sort-Object Name)) {
        $minuten = ($g.Group | Measure-Object Minuten -Sum).Sum
        $stunden = [math]::Round($minuten / 60, 2)
        [pscustomobject]@{
            Name         = $g.Name
            Schichten    = $g.Count
            Stunden      = $stunden
            Ueberstunden = [math]::Max(0, [math]::Round($stunden - $SollStunden, 2))
        }
    }
}
