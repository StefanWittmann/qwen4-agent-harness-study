BeforeAll {
    . (Join-Path $PSScriptRoot '../Rechnungen/Rechnungen.ps1')
    $script:csv = Join-Path $PSScriptRoot '../daten/rechnungen.csv'
}

Describe 'Mahnliste' {
    It 'mahnt nur unbezahlte überfällige Rechnungen' {
        $m = @(Get-Mahnliste -Rechnungen (Import-Rechnungen -Pfad $script:csv) -Stichtag ([datetime]'2026-03-01'))
        ($m.Nummer -join ',') | Should -Be 'R-1002,R-1003'
    }
    It 'rechnet Stufe, Gebühr, Zinsen' {
        $m = @(Get-Mahnliste -Rechnungen (Import-Rechnungen -Pfad $script:csv) -Stichtag ([datetime]'2026-03-01'))
        $m[1].TageUeberfaellig | Should -Be 9
        $m[1].Mahnstufe | Should -Be 1
        $m[1].Verzugszinsen | Should -Be 0.11
    }
    It 'Kundenbericht mit Offen' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv) -MitOffen)
        ($b | Where-Object Kunde -eq 'Autohaus Klein').Offen | Should -Be 0
    }
}
