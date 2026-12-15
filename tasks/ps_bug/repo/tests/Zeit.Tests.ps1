BeforeAll { . (Join-Path $PSScriptRoot '../Schichtplan/Schichtplan.ps1') }

Describe 'Zeit' {
    It 'wandelt Uhrzeiten in Minuten' {
        ConvertTo-Minuten '00:00' | Should -Be 0
        ConvertTo-Minuten '08:30' | Should -Be 510
        ConvertTo-Minuten '23:59' | Should -Be 1439
    }
    It 'weist ungültige Uhrzeiten ab' {
        { ConvertTo-Minuten '25:00' } | Should -Throw
        { ConvertTo-Minuten 'abc' } | Should -Throw
    }
    It 'berechnet die Dauer am selben Tag' {
        Get-DauerMinuten -Beginn '08:00' -Ende '16:30' | Should -Be 510
    }
    It 'formatiert Stunden' {
        Format-Stunden 450 | Should -Be '7.5'
        Format-Stunden 480 | Should -Be '8'
    }
}
