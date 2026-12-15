# Zeitrechnung für den Schichtplan. Alle Zeiten sind Uhrzeiten im Format HH:mm (24 Stunden).

function ConvertTo-Minuten {
    <# Wandelt "HH:mm" in Minuten seit Mitternacht um. Ungültige Angaben (z. B. "25:00", "7:5", "abc") werfen einen Fehler. #>
    param([Parameter(Mandatory)][string]$Uhrzeit)
    if ($Uhrzeit -notmatch '^(\d{2}):(\d{2})$') { throw "Ungültige Uhrzeit: '$Uhrzeit'" }
    $h = [int]$Matches[1]; $m = [int]$Matches[2]
    if ($h -gt 23 -or $m -gt 59) { throw "Ungültige Uhrzeit: '$Uhrzeit'" }
    return $h * 60 + $m
}

function Get-DauerMinuten {
    <#
    Dauer zwischen Beginn und Ende in Minuten.
    Liegt das Ende vor dem Beginn, endet die Schicht am Folgetag (Nachtschicht, z. B. 22:00 bis 06:00 = 480).
    Sind Beginn und Ende gleich, ist die Dauer 0 (keine 24-Stunden-Schicht).
    #>
    param([Parameter(Mandatory)][string]$Beginn, [Parameter(Mandatory)][string]$Ende)
    $b = ConvertTo-Minuten $Beginn
    $e = ConvertTo-Minuten $Ende
    if ($e -lt $b) { $e += 24 * 60 }
    return $e - $b
}

function Format-Stunden {
    <# Minuten als Dezimalstunden mit höchstens zwei Nachkommastellen, immer mit Punkt (450 -> 7.5). #>
    param([Parameter(Mandatory)][int]$Minuten)
    return [math]::Round($Minuten / 60, 2).ToString([cultureinfo]::InvariantCulture)
}
