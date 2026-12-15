# Auftrag: Landing Page für „Taktwerk“

Taktwerk ist eine Zeiterfassung für Handwerksbetriebe mit 3 bis 50 Beschäftigten: Stunden am Handy stempeln,
Baustellen zuordnen, am Monatsende eine saubere Lohnliste. Die Seite soll Inhaberinnen und Inhaber überzeugen,
eine Vorführung anzufragen. Ton: klar, handfest, ohne Werbesprache. Sprache: Deutsch.

## Technik

- Genau drei eigene Dateien: `index.html`, `css/style.css`, `js/main.js`. Kein Framework, kein Build-Schritt.
- Keine Dateien aus dem Netz: keine Schriften, Skripte, Stylesheets oder Bilder von fremden Adressen. Grafik als
  CSS oder eingebettetes SVG.
- `<html lang="de">`, ein `<title>` mit dem Wort „Taktwerk“, eine `<meta name="description">` mit 50 bis 160 Zeichen
  und die übliche `<meta name="viewport">` für Telefone.
- Die Browser-Konsole bleibt leer: keine Fehler, keine Warnungen.
- Die Seite funktioniert bei 1280 px und bei 390 px Breite. Am Telefon gibt es kein Scrollen zur Seite.
- Jedes `<img>` hat einen `alt`-Text. Jedes Formularfeld hat ein `<label for="...">`.

## Aufbau, von oben nach unten

### Kopf

- Ein `<header>` mit dem Schriftzug „Taktwerk“ und der Navigation `<nav id="hauptmenue">` mit vier Links in dieser
  Reihenfolge: „Funktionen“ (`#funktionen`), „Preise“ (`#preise`), „Fragen“ (`#faq`), „Kontakt“ (`#kontakt`).
- Ein Knopf `<button id="menue-knopf" aria-controls="hauptmenue">` mit dem Attribut `aria-expanded`.
  - Ab 700 px Breite: Der Knopf ist unsichtbar, die Navigation immer sichtbar.
  - Unter 700 px: Der Knopf ist sichtbar, die Navigation zunächst unsichtbar (`aria-expanded="false"`). Ein Klick
    zeigt sie (`aria-expanded="true"`), ein zweiter Klick verbirgt sie wieder. Ein Klick auf einen Link der
    Navigation schließt sie ebenfalls.

### Einstieg

- Genau eine `<h1>` auf der ganzen Seite, mit dem Nutzen in einem Satz.
- Ein Absatz darunter und ein Link `<a class="cta" href="#kontakt">` mit dem Text „Vorführung anfragen“.

### Funktionen: `<section id="funktionen">`

- Eine `<h2>` und genau sechs Karten `<article class="karte">`, jede mit einer `<h3>` und einem Absatz. Themen:
  Stempeln am Handy, Baustellen zuordnen, Pausen und Überstunden, Urlaub und Krankheit, Export für die
  Lohnbuchhaltung, Arbeiten ohne Netz.

### Preise: `<section id="preise">`

- Drei Tarife als `<article class="tarif">` mit dem Attribut `data-tarif`: `start`, `team`, `betrieb`, in dieser
  Reihenfolge. Jeder Tarif hat eine `<h3>`, den Preis in einem Element mit der Klasse `preis`, eine Liste mit
  mindestens drei Leistungen und einen Link `href="#kontakt"`.
- Der Tarif `team` trägt zusätzlich die Klasse `empfohlen` und ist sichtbar hervorgehoben.
- Ein Kontrollkästchen `<input type="checkbox" id="abrechnung-jaehrlich">` mit Label „Jährlich zahlen (zwei Monate
  geschenkt)“ schaltet die Preise um:

  | Tarif | monatlich | jährlich |
  |---|---|---|
  | start | 9 € pro Monat | 90 € pro Jahr |
  | team | 19 € pro Monat | 190 € pro Jahr |
  | betrieb | 49 € pro Monat | 490 € pro Jahr |

  Im Element `.preis` steht genau dieser Text, zum Beispiel „19 € pro Monat“. Beim Laden gilt monatlich.

### Fragen: `<section id="faq">`

- Mindestens vier Fragen als `<details>` mit `<summary>`. Beim Laden sind alle geschlossen.

### Kontakt: `<section id="kontakt">`

- Ein Formular `<form id="kontaktformular" novalidate>` mit:
  - `<input id="name" name="name" type="text">` (Pflicht),
  - `<input id="email" name="email" type="email">` (Pflicht, muss wie eine E-Mail-Adresse aussehen),
  - `<textarea id="nachricht" name="nachricht">` (Pflicht, mindestens 20 Zeichen),
  - `<input id="datenschutz" name="datenschutz" type="checkbox">` (muss angehakt sein),
  - einem `<button type="submit">` mit dem Text „Anfrage senden“.
- Das Formular schickt nichts ins Netz und lädt die Seite nicht neu. Geprüft wird in `js/main.js` beim Absenden:
  - Jedes ungültige Feld bekommt `aria-invalid="true"`, und direkt zu ihm gehört eine sichtbare Meldung in einem
    Element mit der Klasse `fehler` und der ID `fehler-<feld>` (also `fehler-name`, `fehler-email`,
    `fehler-nachricht`, `fehler-datenschutz`). Gültige Felder haben kein `aria-invalid="true"`, und ihre Meldung
    ist leer oder unsichtbar.
  - Sind alle Felder gültig, verschwindet das Formular, und das Element `<p id="formular-erfolg">` wird sichtbar
    mit dem Text „Danke, <Name>! Wir melden uns innerhalb eines Werktags.“ Vorher ist es unsichtbar.

### Fuß

- Ein `<footer>` mit „© 2026 Taktwerk“ und einem Link „Impressum“.

## Gestaltung

- Eine ruhige, eigenständige Farbwelt mit gutem Kontrast; eine Akzentfarbe für Knöpfe und den empfohlenen Tarif.
- Großzügige Abstände, gut lesbare Schriftgröße (mindestens 16 px Fließtext), Karten und Tarife am Desktop
  nebeneinander, am Telefon untereinander.
- Knöpfe und Links sind am Telefon mindestens 40 px hoch.
