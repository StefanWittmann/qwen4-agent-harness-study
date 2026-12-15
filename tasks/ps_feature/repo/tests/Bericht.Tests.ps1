BeforeAll {
    . (Join-Path $PSScriptRoot '../Rechnungen/Rechnungen.ps1')
    $script:csv = Join-Path $PSScriptRoot '../daten/rechnungen.csv'
}

Describe 'Import und Kundenbericht' {
    It 'liest die CSV' {
        @(Import-Rechnungen -Pfad $script:csv).Count | Should -Be 5
    }
    It 'fasst je Kunde zusammen und sortiert nach Brutto' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv))
        ($b.Kunde -join '|') | Should -Be 'Tischlerei Voss|Bäckerei Roth|Autohaus Klein'
        $b[0].Anzahl | Should -Be 2
        $b[0].Netto | Should -Be 1280
        $b[0].Brutto | Should -Be 1513.6
    }
    It 'hat keine Spalte Offen' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv))
        $b[0].PSObject.Properties.Name -join ',' | Should -Be 'Kunde,Anzahl,Netto,Brutto'
    }
}
