BeforeAll {
    . (Join-Path $PSScriptRoot '../Schichtplan/Schichtplan.ps1')
    $script:csv = Join-Path $PSScriptRoot '../daten/schichten.csv'
}

Describe 'Wochenbericht' {
    It 'liest die CSV' {
        @(Import-Schichten -Pfad $script:csv).Count | Should -Be 5
    }
    It 'rechnet Tagschichten' {
        $b = Get-Wochenbericht -Schichten (Import-Schichten -Pfad $script:csv)
        ($b | Where-Object Name -eq 'Anna').Stunden | Should -Be 16
        ($b | Where-Object Name -eq 'Clara').Stunden | Should -Be 8
    }
    It 'sortiert nach Name' {
        $b = Get-Wochenbericht -Schichten (Import-Schichten -Pfad $script:csv)
        ($b.Name -join ',') | Should -Be 'Anna,Ben,Clara'
    }
    It 'rechnet Nachtschichten über Mitternacht' {
        $b = Get-Wochenbericht -Schichten (Import-Schichten -Pfad $script:csv)
        ($b | Where-Object Name -eq 'Ben').Stunden | Should -Be 15
    }
    It 'berechnet Überstunden' {
        $s = 1..6 | ForEach-Object { New-Schicht -Name 'Dora' -Datum "2026-03-0$_" -Beginn '08:00' -Ende '16:00' }
        (Get-Wochenbericht -Schichten $s -SollStunden 40).Ueberstunden | Should -Be 8
    }
}
