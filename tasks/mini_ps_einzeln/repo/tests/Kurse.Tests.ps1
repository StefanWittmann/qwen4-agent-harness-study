BeforeAll {
    . (Join-Path $PSScriptRoot '../Kurse/Kurse.ps1')
    $script:anm = @(
        [pscustomobject]@{ Kurs = 'Yoga'; Name = 'Tom' }
        [pscustomobject]@{ Kurs = 'Yoga'; Name = 'Anna' }
        [pscustomobject]@{ Kurs = 'Malen'; Name = 'Mia' }
        [pscustomobject]@{ Kurs = 'Yoga'; Name = 'Lea' }
    )
}

Describe 'Kurse' {
    It 'erster Teilnehmer bei mehreren' {
        Get-ErsterTeilnehmer -Anmeldungen $script:anm -Kurs 'Yoga' | Should -Be 'Anna'
    }
    It 'erster Teilnehmer bei nur einem' {
        Get-ErsterTeilnehmer -Anmeldungen $script:anm -Kurs 'Malen' | Should -Be 'Mia'
    }
    It 'erster Teilnehmer bei leerem Kurs' {
        Get-ErsterTeilnehmer -Anmeldungen $script:anm -Kurs 'Tanz' | Should -BeNullOrEmpty
    }
    It 'letzter Teilnehmer bei mehreren' {
        Get-LetzterTeilnehmer -Anmeldungen $script:anm -Kurs 'Yoga' | Should -Be 'Tom'
    }
    It 'Kurzinfo bei mehreren' {
        Get-Kurzinfo -Anmeldungen $script:anm -Kurs 'Yoga' | Should -Be 'Yoga: 3 (Anna bis Tom)'
    }
}
