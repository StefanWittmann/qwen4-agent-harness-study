BeforeAll { . (Join-Path $PSScriptRoot '../Schichtplan/Schichtplan.ps1') }

Describe 'Schicht' {
    It 'zieht die Pause ab' {
        Get-SchichtMinuten -Beginn '08:00' -Ende '16:30' -PauseMinuten 30 | Should -Be 480
    }
    It 'wird nie negativ' {
        Get-SchichtMinuten -Beginn '08:00' -Ende '08:20' -PauseMinuten 30 | Should -Be 0
    }
    It 'baut ein Schichtobjekt' {
        $s = New-Schicht -Name 'Anna' -Datum '2026-03-02' -Beginn '08:00' -Ende '12:00'
        $s.Minuten | Should -Be 240
        $s.Datum.Day | Should -Be 2
    }
}
