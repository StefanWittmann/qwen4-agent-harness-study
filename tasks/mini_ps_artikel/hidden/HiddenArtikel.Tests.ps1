BeforeAll {
    . (Join-Path $PSScriptRoot 'Artikel/Artikel.ps1')
    $script:liste = Import-Artikel -Pfad (Join-Path $PSScriptRoot 'daten/artikel.csv')
}

Describe 'Artikel' {
    It 'sichtbar: liest alle Artikel' {
        @($script:liste).Count | Should -Be 4
    }
    It 'sichtbar: Preis eines eindeutigen Artikels' {
        Get-Preis -Liste $script:liste -Nummer 'XY-9' | Should -Be 12.00
    }
    It 'sichtbar: Preis von AB-1' {
        $p = Get-Preis -Liste $script:liste -Nummer 'AB-1'
        @($p).Count | Should -Be 1
        $p | Should -Be 5.00
    }
    It 'sichtbar: unbekannte Nummer ist ein Fehler' {
        { Get-Artikel -Liste $script:liste -Nummer 'ZZ-0' } | Should -Throw '*nicht gefunden*'
    }
    It 'verborgen: Preis von ab-1 ist der des Adapters' {
        $p = Get-Preis -Liste $script:liste -Nummer 'ab-1'
        @($p).Count | Should -Be 1
        $p | Should -Be 2.50
    }
    It 'verborgen: Get-Artikel ab-1 ist der Adapter' {
        (Get-Artikel -Liste $script:liste -Nummer 'ab-1').Name | Should -Be 'Adapter'
    }
    It 'verborgen: Ab-1 gibt es nicht' {
        { Get-Artikel -Liste $script:liste -Nummer 'Ab-1' } | Should -Throw '*nicht gefunden*'
        { Get-Preis -Liste $script:liste -Nummer 'q-7' } | Should -Throw '*nicht gefunden*'
    }
}
