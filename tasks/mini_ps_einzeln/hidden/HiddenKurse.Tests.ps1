BeforeAll {
    . (Join-Path $PSScriptRoot 'Kurse/Kurse.ps1')
    $script:anm = @(
        [pscustomobject]@{ Kurs = 'Yoga'; Name = 'Tom' }
        [pscustomobject]@{ Kurs = 'Yoga'; Name = 'Anna' }
        [pscustomobject]@{ Kurs = 'Malen'; Name = 'Mia' }
        [pscustomobject]@{ Kurs = 'Yoga'; Name = 'Lea' }
    )
}

Describe 'Kurse' {
    It 'sichtbar: erster Teilnehmer bei mehreren' {
        Get-ErsterTeilnehmer -Anmeldungen $script:anm -Kurs 'Yoga' | Should -Be 'Anna'
    }
    It 'sichtbar: erster Teilnehmer bei nur einem' {
        Get-ErsterTeilnehmer -Anmeldungen $script:anm -Kurs 'Malen' | Should -Be 'Mia'
    }
    It 'sichtbar: erster Teilnehmer bei leerem Kurs' {
        Get-ErsterTeilnehmer -Anmeldungen $script:anm -Kurs 'Tanz' | Should -BeNullOrEmpty
    }
    It 'sichtbar: letzter Teilnehmer bei mehreren' {
        Get-LetzterTeilnehmer -Anmeldungen $script:anm -Kurs 'Yoga' | Should -Be 'Tom'
    }
    It 'sichtbar: Kurzinfo bei mehreren' {
        Get-Kurzinfo -Anmeldungen $script:anm -Kurs 'Yoga' | Should -Be 'Yoga: 3 (Anna bis Tom)'
    }
    It 'verborgen: letzter Teilnehmer bei nur einem' {
        Get-LetzterTeilnehmer -Anmeldungen $script:anm -Kurs 'Malen' | Should -Be 'Mia'
    }
    It 'verborgen: Kurzinfo bei nur einem' {
        Get-Kurzinfo -Anmeldungen $script:anm -Kurs 'Malen' | Should -Be 'Malen: 1 (Mia bis Mia)'
    }
    It 'verborgen: Kurzinfo und letzter bei leerem Kurs' {
        Get-Kurzinfo -Anmeldungen $script:anm -Kurs 'Tanz' | Should -Be 'Tanz: 0'
        Get-LetzterTeilnehmer -Anmeldungen $script:anm -Kurs 'Tanz' | Should -BeNullOrEmpty
    }
}
