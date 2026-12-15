# Teilnehmerlisten für Kurse. Eine Anmeldung ist ein Objekt mit den Eigenschaften Kurs und Name.
# Laden: . ./Kurse/Kurse.ps1

function Get-Teilnehmer {
    <# Die Namen der Teilnehmer eines Kurses, alphabetisch. Die Aufrufer behandeln das Ergebnis als Liste,
       auch wenn es nur einen oder keinen Teilnehmer gibt. #>
    param([object[]]$Anmeldungen, [Parameter(Mandatory)][string]$Kurs)
    $Anmeldungen | Where-Object Kurs -eq $Kurs | ForEach-Object Name | Sort-Object
}

function Get-ErsterTeilnehmer {
    <# Der alphabetisch erste Name; $null, wenn der Kurs leer ist. #>
    param([object[]]$Anmeldungen, [Parameter(Mandatory)][string]$Kurs)
    $namen = @(Get-Teilnehmer -Anmeldungen $Anmeldungen -Kurs $Kurs)
    if ($namen.Count -eq 0) { return $null }
    $namen[0]
}

function Get-LetzterTeilnehmer {
    <# Der alphabetisch letzte Name; $null, wenn der Kurs leer ist. #>
    param([object[]]$Anmeldungen, [Parameter(Mandatory)][string]$Kurs)
    $namen = @(Get-Teilnehmer -Anmeldungen $Anmeldungen -Kurs $Kurs)
    if ($namen.Count -eq 0) { return $null }
    $namen[-1]
}

function Get-Kurzinfo {
    <# Eine Zeile für die Übersicht: "Yoga: 3 (Anna bis Tom)", bei leerem Kurs "Yoga: 0". #>
    param([object[]]$Anmeldungen, [Parameter(Mandatory)][string]$Kurs)
    $namen = @(Get-Teilnehmer -Anmeldungen $Anmeldungen -Kurs $Kurs)
    if ($namen.Count -eq 0) { return "${Kurs}: 0" }
    '{0}: {1} ({2} bis {3})' -f $Kurs, $namen.Count, $namen[0], $namen[-1]
}
