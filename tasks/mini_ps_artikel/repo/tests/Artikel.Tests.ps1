BeforeAll {
    . (Join-Path $PSScriptRoot '../Artikel/Artikel.ps1')
    $script:liste = Import-Artikel -Pfad (Join-Path $PSScriptRoot '../daten/artikel.csv')
}

Describe 'Artikel' {
    It 'liest alle Artikel' {
        @($script:liste).Count | Should -Be 4
    }
    It 'Preis eines eindeutigen Artikels' {
        Get-Preis -Liste $script:liste -Nummer 'XY-9' | Should -Be 12.00
    }
    It 'Preis von AB-1' {
        $p = Get-Preis -Liste $script:liste -Nummer 'AB-1'
        @($p).Count | Should -Be 1
        $p | Should -Be 5.00
    }
    It 'unbekannte Nummer ist ein Fehler' {
        { Get-Artikel -Liste $script:liste -Nummer 'ZZ-0' } | Should -Throw '*nicht gefunden*'
    }
}
