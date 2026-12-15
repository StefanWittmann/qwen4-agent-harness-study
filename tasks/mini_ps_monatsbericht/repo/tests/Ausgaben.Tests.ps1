BeforeAll {
    . (Join-Path $PSScriptRoot '../Ausgaben/Ausgaben.ps1')
    $script:csv = Join-Path $PSScriptRoot '../daten/ausgaben.csv'
}

Describe 'Ausgaben' {
    It 'liest alle Buchungen' {
        $a = Import-Ausgaben -Pfad $script:csv
        @($a).Count | Should -Be 4
        $a[0].Cent | Should -Be 1250
        $a[0].Datum.Month | Should -Be 3
    }
    It 'Summen je Kategorie' {
        $s = Get-Kategoriesummen -Ausgaben (Import-Ausgaben -Pfad $script:csv)
        ($s.Kategorie -join ',') | Should -Be 'Bahn,Essen'
        ($s | Where-Object Kategorie -eq 'Essen').Cent | Should -Be 2449
    }
}
