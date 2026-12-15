BeforeAll { . (Join-Path $PSScriptRoot '../Rechnungen/Rechnungen.ps1') }

Describe 'Rechnung' {
    It 'rundet Brutto kaufmännisch' {
        Get-Brutto -Netto 0.50 -Satz 0.19 | Should -Be 0.6
        Get-Brutto -Netto 100 -Satz 0.19 | Should -Be 119
        Get-Brutto -Netto 0.25 -Satz 0.10 | Should -Be 0.28
    }
    It 'baut Rechnungen mit und ohne Zahlungsdatum' {
        $r = New-Rechnung -Nummer 'X1' -Kunde 'A' -Netto 100 -Faellig '2026-03-01'
        $r.Bezahlt | Should -BeNullOrEmpty
        $r.Brutto | Should -Be 119
        (New-Rechnung -Nummer 'X2' -Kunde 'A' -Netto 100 -Faellig '2026-03-01' -Bezahlt '2026-03-02').Bezahlt.Day | Should -Be 2
    }
}
