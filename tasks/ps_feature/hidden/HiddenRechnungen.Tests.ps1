BeforeAll {
    . (Join-Path $PSScriptRoot 'Rechnungen/Rechnungen.ps1')
    $script:csv = Join-Path $PSScriptRoot 'daten/rechnungen.csv'
    function script:Neu($nr, $kunde, $netto, $faellig, $bezahlt = '') {
        New-Rechnung -Nummer $nr -Kunde $kunde -Netto $netto -Faellig $faellig -Bezahlt $bezahlt
    }
}

Describe 'Altes Verhalten' {
    It 'alt: Brutto kaufmännisch gerundet' {
        Get-Brutto -Netto 0.50 -Satz 0.19 | Should -Be 0.6
        Get-Brutto -Netto 0.25 -Satz 0.10 | Should -Be 0.28
    }
    It 'alt: Rechnungen mit und ohne Zahlungsdatum' {
        (Neu 'X1' 'A' 100 '2026-03-01').Bezahlt | Should -BeNullOrEmpty
        (Neu 'X2' 'A' 100 '2026-03-01' '2026-03-02').Bezahlt.Day | Should -Be 2
    }
    It 'alt: CSV lesen' {
        @(Import-Rechnungen -Pfad $script:csv).Count | Should -Be 5
    }
    It 'alt: Kundenbericht Summen und Reihenfolge' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv))
        ($b.Kunde -join '|') | Should -Be 'Tischlerei Voss|Bäckerei Roth|Autohaus Klein'
        $b[0].Brutto | Should -Be 1513.6
        $b[1].Brutto | Should -Be 1488.1
    }
    It 'alt: Kundenbericht ohne Schalter hat keine Spalte Offen' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv))
        $b[0].PSObject.Properties.Name -join ',' | Should -Be 'Kunde,Anzahl,Netto,Brutto'
    }
}

Describe 'Mahnliste' {
    It 'mahn: Fälligkeit am Stichtag ist nicht überfällig' {
        $r = Neu 'M1' 'A' 100 '2026-03-10'
        @(Get-Mahnliste -Rechnungen @($r) -Stichtag ([datetime]'2026-03-10')).Count | Should -Be 0
    }
    It 'mahn: ein Tag überfällig' {
        $r = Neu 'M1' 'A' 100 '2026-03-10'
        $m = @(Get-Mahnliste -Rechnungen @($r) -Stichtag ([datetime]'2026-03-11'))
        $m.Count | Should -Be 1
        $m[0].TageUeberfaellig | Should -Be 1
        $m[0].Mahnstufe | Should -Be 1
    }
    It 'mahn: bezahlte Rechnungen fehlen, auch wenn sie spät bezahlt wurden' {
        $r = Neu 'M1' 'A' 100 '2026-01-10' '2026-03-01'
        @(Get-Mahnliste -Rechnungen @($r) -Stichtag ([datetime]'2026-04-01')).Count | Should -Be 0
    }
    It 'mahn: Stufengrenze 14 Tage ist Stufe 1' {
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-03-01') -Stichtag ([datetime]'2026-03-15'))
        $m[0].TageUeberfaellig | Should -Be 14
        $m[0].Mahnstufe | Should -Be 1
        $m[0].Mahngebuehr | Should -Be 0
    }
    It 'mahn: Stufengrenze 15 Tage ist Stufe 2' {
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-03-01') -Stichtag ([datetime]'2026-03-16'))
        $m[0].Mahnstufe | Should -Be 2
        $m[0].Mahngebuehr | Should -Be 5
    }
    It 'mahn: Stufengrenze 30 Tage ist Stufe 2' {
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-03-01') -Stichtag ([datetime]'2026-03-31'))
        $m[0].TageUeberfaellig | Should -Be 30
        $m[0].Mahnstufe | Should -Be 2
    }
    It 'mahn: Stufengrenze 31 Tage ist Stufe 3' {
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-03-01') -Stichtag ([datetime]'2026-04-01'))
        $m[0].Mahnstufe | Should -Be 3
        $m[0].Mahngebuehr | Should -Be 10
    }
    It 'mahn: Verzugszinsen auf zwei Stellen gerundet' {
        # Brutto 1190, 20 Tage: 1190 * 0.05 * 20 / 365 = 3.2602... -> 3.26
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 1000 '2026-03-01') -Stichtag ([datetime]'2026-03-21'))
        $m[0].Verzugszinsen | Should -Be 3.26
    }
    It 'mahn: kaufmännisch aufrunden bei genau 5' {
        # Brutto 36.50, Satz 0: Zinsen je Tag genau 0.005
        $r = New-Rechnung -Nummer 'M1' -Kunde 'A' -Netto 36.50 -Satz 0 -Faellig '2026-03-01'
        (@(Get-Mahnliste -Rechnungen @($r) -Stichtag ([datetime]'2026-03-02')))[0].Verzugszinsen | Should -Be 0.01
        (@(Get-Mahnliste -Rechnungen @($r) -Stichtag ([datetime]'2026-03-06')))[0].Verzugszinsen | Should -Be 0.03
    }
    It 'mahn: Forderung ist Brutto plus Gebühr plus Zinsen' {
        # Brutto 1190, 40 Tage: Zinsen 6.52, Gebühr 10
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 1000 '2026-03-01') -Stichtag ([datetime]'2026-04-10'))
        $m[0].Verzugszinsen | Should -Be 6.52
        $m[0].Forderung | Should -Be 1206.52
    }
    It 'mahn: Spalten in vorgegebener Reihenfolge' {
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-03-01') -Stichtag ([datetime]'2026-03-05'))
        ($m[0].PSObject.Properties.Name -join ',') | Should -Be 'Nummer,Kunde,Brutto,TageUeberfaellig,Mahnstufe,Mahngebuehr,Verzugszinsen,Forderung'
    }
    It 'mahn: sortiert nach Tagen absteigend, dann nach Nummer' {
        $rs = @(
            Neu 'M3' 'A' 100 '2026-03-05'
            Neu 'M2' 'B' 100 '2026-03-01'
            Neu 'M1' 'C' 100 '2026-03-05'
            Neu 'M4' 'D' 100 '2026-02-01'
        )
        $m = @(Get-Mahnliste -Rechnungen $rs -Stichtag ([datetime]'2026-03-20'))
        ($m.Nummer -join ',') | Should -Be 'M4,M2,M1,M3'
    }
    It 'mahn: Uhrzeit des Stichtags zählt nicht' {
        $m = @(Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-03-10') -Stichtag ([datetime]'2026-03-12 18:30'))
        $m[0].TageUeberfaellig | Should -Be 2
    }
    It 'mahn: leere Ausgabe wenn nichts zu mahnen ist' {
        $r = Get-Mahnliste -Rechnungen @(Neu 'M1' 'A' 100 '2026-05-01') -Stichtag ([datetime]'2026-03-01')
        $null -eq $r -or @($r).Count -eq 0 | Should -BeTrue
        @($r).Count | Should -Be 0
    }
    It 'mahn: Eingabeobjekte bleiben unverändert' {
        $r = Neu 'M1' 'A' 100 '2026-03-01'
        $vorher = $r | ConvertTo-Json -Compress
        $null = Get-Mahnliste -Rechnungen @($r) -Stichtag ([datetime]'2026-04-10')
        ($r | ConvertTo-Json -Compress) | Should -Be $vorher
    }
    It 'mahn: Beispieldatei zum Stichtag 2026-03-01' {
        $m = @(Get-Mahnliste -Rechnungen (Import-Rechnungen -Pfad $script:csv) -Stichtag ([datetime]'2026-03-01'))
        ($m.Nummer -join ',') | Should -Be 'R-1002,R-1003'
        $m[0].Brutto | Should -Be 298.1
        $m[0].TageUeberfaellig | Should -Be 14
        $m[0].Verzugszinsen | Should -Be 0.57
        $m[1].Brutto | Should -Be 85.6
        $m[1].Verzugszinsen | Should -Be 0.11
        $m[1].Forderung | Should -Be 85.71
    }
}

Describe 'Kundenbericht mit Offen' {
    It 'offen: Summe der unbezahlten Rechnungen je Kunde' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv) -MitOffen)
        ($b | Where-Object Kunde -eq 'Tischlerei Voss').Offen | Should -Be 1513.6
        ($b | Where-Object Kunde -eq 'Bäckerei Roth').Offen | Should -Be 298.1
    }
    It 'offen: 0 wenn alles bezahlt ist' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv) -MitOffen)
        ($b | Where-Object Kunde -eq 'Autohaus Klein').Offen | Should -Be 0
    }
    It 'offen: Spalte steht am Ende' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv) -MitOffen)
        $b[0].PSObject.Properties.Name -join ',' | Should -Be 'Kunde,Anzahl,Netto,Brutto,Offen'
    }
    It 'offen: Reihenfolge und übrige Spalten bleiben gleich' {
        $b = @(Get-Kundenbericht -Rechnungen (Import-Rechnungen -Pfad $script:csv) -MitOffen)
        ($b.Kunde -join '|') | Should -Be 'Tischlerei Voss|Bäckerei Roth|Autohaus Klein'
        $b[0].Brutto | Should -Be 1513.6
    }
    It 'offen: Rundung auf zwei Stellen' {
        $rs = @(Neu 'O1' 'A' 0.33 '2026-03-01'; Neu 'O2' 'A' 0.33 '2026-03-01')
        (@(Get-Kundenbericht -Rechnungen $rs -MitOffen))[0].Offen | Should -Be 0.78
    }
}
