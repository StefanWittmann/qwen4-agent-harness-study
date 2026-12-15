# Rechnungsobjekte und Beträge.

function Get-Brutto {
    <# Brutto = Netto * (1 + MwSt-Satz), kaufmännisch auf zwei Nachkommastellen gerundet. Satz als Bruchzahl (0.19). #>
    param([Parameter(Mandatory)][decimal]$Netto, [Parameter(Mandatory)][decimal]$Satz)
    return [math]::Round($Netto * (1 + $Satz), 2, [MidpointRounding]::AwayFromZero)
}

function New-Rechnung {
    <# Baut ein Rechnungsobjekt. Faellig und Bezahlt sind Datumsangaben yyyy-MM-dd; Bezahlt darf leer sein ($null). #>
    param(
        [Parameter(Mandatory)][string]$Nummer,
        [Parameter(Mandatory)][string]$Kunde,
        [Parameter(Mandatory)][decimal]$Netto,
        [decimal]$Satz = 0.19,
        [Parameter(Mandatory)][string]$Faellig,
        [string]$Bezahlt
    )
    $ci = [cultureinfo]::InvariantCulture
    [pscustomobject]@{
        Nummer  = $Nummer
        Kunde   = $Kunde
        Netto   = $Netto
        Satz    = $Satz
        Brutto  = Get-Brutto -Netto $Netto -Satz $Satz
        Faellig = [datetime]::ParseExact($Faellig, 'yyyy-MM-dd', $ci)
        Bezahlt = if ([string]::IsNullOrWhiteSpace($Bezahlt)) { $null } else { [datetime]::ParseExact($Bezahlt, 'yyyy-MM-dd', $ci) }
    }
}
