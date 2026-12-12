# Landing Page Lumen: Soll-Zustand

Die Seite besteht aus `index.html`, `css/style.css` und `js/hero.js`. three.js liegt in `vendor/` (Version 0.187.0)
und wird über die Import Map in `index.html` als `three` eingebunden.

## Kopfbereich

- Der Canvas `#hero-canvas` füllt den ganzen Kopfbereich (`.hero`) und liegt als Hintergrund hinter dem Text.
- `js/hero.js` zeichnet darauf mit einem `THREE.ShaderMaterial` einen Farbverlauf in Blau und Türkis.
- Der Verlauf bewegt sich langsam und dauerhaft.
- Überschrift, Text und der Button "Demo buchen" (`a.cta`) stehen sichtbar über dem Hintergrund und sind anklickbar.

## Übrige Seite

- Abschnitte `#leistungen`, `#ablauf` und `#kontakt`, darunter die Fußzeile.
- Auf einem Telefon (390 px Breite) lässt sich die Seite nicht quer scrollen.

## Abnahme

Die Seite wird in einem Browser geöffnet. Dort darf die Konsole keinen Fehler zeigen.
