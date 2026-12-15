BeforeAll {
    . (Join-Path $PSScriptRoot 'Ausgaben/Ausgaben.ps1')
    $script:csv = Join-Path $PSScriptRoot 'daten/ausgaben.csv'
    $script:leer = Join-Path $PSScriptRoot 'daten/leer.csv'
}

Describe 'Ausgaben' {
    It 'sichtbar: liest alle Buchungen' {
        $a = Import-Ausgaben -Pfad $script:csv
        @($a).Count | Should -Be 4
        $a[0].Cent | Should -Be 1250
    }
    It 'sichtbar: Summen je Kategorie' {
        $s = Get-Kategoriesummen -Ausgaben (Import-Ausgaben -Pfad $script:csv)
        ($s.Kategorie -join ',') | Should -Be 'Bahn,Essen'
        ($s | Where-Object Kategorie -eq 'Essen').Cent | Should -Be 2449
    }
    It 'verborgen: Monatsbericht März' {
        $b = Get-Monatsbericht -Pfad $script:csv -Monat '2026-03'
        @($b).Count | Should -Be 1
        $b.Monat | Should -Be '2026-03'
        $b.Anzahl | Should -Be 3
        $b.Cent | Should -Be 4550
    }
    It 'verborgen: Monatsbericht mit einer Buchung' {
        $b = Get-Monatsbericht -Pfad $script:csv -Monat '2026-04'
        $b.Anzahl | Should -Be 1
        $b.Cent | Should -Be 799
    }
    It 'verborgen: Monat ohne Buchungen' {
        $b = Get-Monatsbericht -Pfad $script:csv -Monat '2026-05'
        @($b).Count | Should -Be 1
        $b.Anzahl | Should -Be 0
        $b.Cent | Should -BeOfType [ValueType]
        $b.Cent | Should -Be 0
    }
    It 'verborgen: CSV nur mit Kopfzeile' {
        $b = Get-Monatsbericht -Pfad $script:leer -Monat '2026-03'
        @($b).Count | Should -Be 1
        $b.Anzahl | Should -Be 0
        $b.Cent | Should -BeOfType [ValueType]
        $b.Cent | Should -Be 0
    }
}
