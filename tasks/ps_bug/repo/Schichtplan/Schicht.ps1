# Eine Schicht und ihre bezahlte Arbeitszeit.

function Get-SchichtMinuten {
    <#
    Bezahlte Minuten einer Schicht: Dauer von Beginn bis Ende minus unbezahlte Pause.
    Das Ergebnis ist nie negativ (eine Pause länger als die Schicht ergibt 0).
    #>
    param([Parameter(Mandatory)][string]$Beginn, [Parameter(Mandatory)][string]$Ende, [int]$PauseMinuten = 0)
    $netto = (Get-DauerMinuten -Beginn $Beginn -Ende $Ende) - $PauseMinuten
    return [math]::Max(0, $netto)
}

function New-Schicht {
    <# Baut ein Schichtobjekt. Datum ist der Tag des Schichtbeginns (yyyy-MM-dd). #>
    param(
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][string]$Datum,
        [Parameter(Mandatory)][string]$Beginn,
        [Parameter(Mandatory)][string]$Ende,
        [int]$PauseMinuten = 0
    )
    [pscustomobject]@{
        Name         = $Name
        Datum        = [datetime]::ParseExact($Datum, 'yyyy-MM-dd', [cultureinfo]::InvariantCulture)
        Beginn       = $Beginn
        Ende         = $Ende
        PauseMinuten = $PauseMinuten
        Minuten      = Get-SchichtMinuten -Beginn $Beginn -Ende $Ende -PauseMinuten $PauseMinuten
    }
}
