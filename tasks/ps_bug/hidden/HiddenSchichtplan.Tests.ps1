BeforeAll {
    . (Join-Path $PSScriptRoot 'Schichtplan/Schichtplan.ps1')
    $script:csv = Join-Path $PSScriptRoot 'daten/schichten.csv'
}

Describe 'Zeit' {
    It 'zeit: wandelt Uhrzeiten in Minuten' {
        ConvertTo-Minuten '00:00' | Should -Be 0
        ConvertTo-Minuten '08:30' | Should -Be 510
        ConvertTo-Minuten '23:59' | Should -Be 1439
    }
    It 'zeit: weist ungültige Uhrzeiten ab' {
        { ConvertTo-Minuten '25:00' } | Should -Throw
        { ConvertTo-Minuten '7:5' } | Should -Throw
        { ConvertTo-Minuten 'abc' } | Should -Throw
    }
    It 'zeit: Dauer am selben Tag' {
        Get-DauerMinuten -Beginn '08:00' -Ende '16:30' | Should -Be 510
    }
    It 'zeit: Dauer einer Nachtschicht 22:00 bis 06:00' {
        Get-DauerMinuten -Beginn '22:00' -Ende '06:00' | Should -Be 480
    }
    It 'zeit: Dauer bis genau Mitternacht' {
        Get-DauerMinuten -Beginn '18:00' -Ende '00:00' | Should -Be 360
    }
    It 'zeit: Dauer ab Mitternacht' {
        Get-DauerMinuten -Beginn '00:00' -Ende '06:30' | Should -Be 390
    }
    It 'zeit: Dauer um eine Minute über Mitternacht' {
        Get-DauerMinuten -Beginn '23:59' -Ende '00:01' | Should -Be 2
    }
    It 'zeit: gleiche Zeiten ergeben 0' {
        Get-DauerMinuten -Beginn '09:00' -Ende '09:00' | Should -Be 0
    }
    It 'zeit: Dauer weist ungültige Eingaben ab' {
        { Get-DauerMinuten -Beginn '22:00' -Ende '24:00' } | Should -Throw
    }
    It 'zeit: formatiert Stunden' {
        Format-Stunden 450 | Should -Be '7.5'
        Format-Stunden 480 | Should -Be '8'
        Format-Stunden 100 | Should -Be '1.67'
    }
}

Describe 'Schicht' {
    It 'schicht: zieht die Pause ab' {
        Get-SchichtMinuten -Beginn '08:00' -Ende '16:30' -PauseMinuten 30 | Should -Be 480
    }
    It 'schicht: Pause länger als Schicht ergibt 0' {
        Get-SchichtMinuten -Beginn '08:00' -Ende '08:20' -PauseMinuten 30 | Should -Be 0
    }
    It 'schicht: Nachtschicht mit Pause' {
        Get-SchichtMinuten -Beginn '22:00' -Ende '06:00' -PauseMinuten 30 | Should -Be 450
    }
    It 'schicht: Nachtschicht kurz vor Mitternacht beginnend' {
        Get-SchichtMinuten -Beginn '23:30' -Ende '05:30' -PauseMinuten 0 | Should -Be 360
    }
    It 'schicht: Schichtobjekt einer Nachtschicht' {
        $s = New-Schicht -Name 'Ben' -Datum '2026-03-02' -Beginn '21:00' -Ende '05:00' -PauseMinuten 60
        $s.Minuten | Should -Be 420
        $s.Datum.Day | Should -Be 2
        $s.Beginn | Should -Be '21:00'
    }
    It 'schicht: Schichtobjekt einer Tagschicht' {
        (New-Schicht -Name 'Anna' -Datum '2026-03-02' -Beginn '08:00' -Ende '12:00').Minuten | Should -Be 240
    }
}

Describe 'Bericht' {
    It 'bericht: liest die CSV' {
        @(Import-Schichten -Pfad $script:csv).Count | Should -Be 5
    }
    It 'bericht: Tagschichten' {
        $b = Get-Wochenbericht -Schichten (Import-Schichten -Pfad $script:csv)
        ($b | Where-Object Name -eq 'Anna').Stunden | Should -Be 16
        ($b | Where-Object Name -eq 'Clara').Stunden | Should -Be 8
    }
    It 'bericht: sortiert nach Name' {
        $b = Get-Wochenbericht -Schichten (Import-Schichten -Pfad $script:csv)
        ($b.Name -join ',') | Should -Be 'Anna,Ben,Clara'
    }
    It 'bericht: Nachtschichten über Mitternacht' {
        $b = Get-Wochenbericht -Schichten (Import-Schichten -Pfad $script:csv)
        ($b | Where-Object Name -eq 'Ben').Stunden | Should -Be 15
    }
    It 'bericht: Überstunden bei Tagschichten' {
        $s = 1..6 | ForEach-Object { New-Schicht -Name 'Dora' -Datum "2026-03-0$_" -Beginn '08:00' -Ende '16:00' }
        (Get-Wochenbericht -Schichten $s -SollStunden 40).Ueberstunden | Should -Be 8
    }
    It 'bericht: Überstunden mit Nachtschichten' {
        $s = 1..5 | ForEach-Object { New-Schicht -Name 'Emil' -Datum "2026-03-0$_" -Beginn '22:00' -Ende '07:00' -PauseMinuten 60 }
        $r = Get-Wochenbericht -Schichten $s -SollStunden 35
        $r.Stunden | Should -Be 40
        $r.Ueberstunden | Should -Be 5
    }
    It 'bericht: keine negativen Überstunden' {
        $s = New-Schicht -Name 'Fritz' -Datum '2026-03-02' -Beginn '23:00' -Ende '03:00'
        (Get-Wochenbericht -Schichten $s).Ueberstunden | Should -Be 0
    }
    It 'bericht: Schichtanzahl und gemischte Schichten' {
        $s = @(
            New-Schicht -Name 'Gina' -Datum '2026-03-02' -Beginn '06:00' -Ende '14:00' -PauseMinuten 30
            New-Schicht -Name 'Gina' -Datum '2026-03-03' -Beginn '20:00' -Ende '04:00' -PauseMinuten 45
        )
        $r = Get-Wochenbericht -Schichten $s
        $r.Schichten | Should -Be 2
        $r.Stunden | Should -Be 14.75
    }
}
