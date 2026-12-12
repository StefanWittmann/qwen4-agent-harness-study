# Landing Page Lumen: Auftrag

Lumen ist ein Energiemonitoring für Betriebe: Es liest Zähler, Wechselrichter und Speicher aus und zeigt, welche
Anlage wann zu viel Strom verbraucht. Gebraucht wird eine Landing Page, die ein Geschäftsführer ernst nimmt:
ruhig, klar gegliedert, gut lesbar, auf Deutsch.

## Dateien

- `index.html`, `css/style.css`, `js/hero.js`. Kein Build-Schritt, keine weiteren Bibliotheken, nichts aus dem Netz
  (keine Schriften, Bilder oder Skripte von fremden Servern).
- three.js liegt in `vendor/` (Version 0.187.0). `index.html` bindet es über eine Import Map als `three` ein:
  `<script type="importmap">{ "imports": { "three": "./vendor/three.module.js" } }</script>`
- `js/hero.js` wird als Modul geladen: `<script type="module" src="js/hero.js"></script>`

## Kopfbereich

- Ein Abschnitt mit einem Canvas `#hero-canvas` als Hintergrund. Der Canvas füllt die ganze Breite und mindestens
  60 % der Fensterhöhe.
- `js/hero.js` zeichnet darauf mit einem `THREE.ShaderMaterial` (eigener Vertex- und Fragment-Shader) einen
  weichen Farbverlauf, der sich langsam und dauerhaft bewegt. Kein einfarbiges Bild, kein Standbild.
- Über dem Hintergrund stehen sichtbar und anklickbar: eine Überschrift `h1` und ein Button `a.cta`, der auf
  `#kontakt` verweist.

## Übrige Seite

- Eine Navigation (`nav`) im Kopf der Seite.
- Abschnitt `#leistungen` mit mindestens drei Leistungen.
- Abschnitt `#kontakt` mit einem Formular (E-Mail-Feld und Absenden-Knopf).
- Eine Fußzeile (`footer`).
- Auf einem Telefon (390 px Breite) lässt sich die Seite nicht quer scrollen, und Überschrift und Button bleiben
  sichtbar.

## Abnahme

Die Seite wird in einem Browser geöffnet, am Desktop (1280 px) und am Telefon (390 px). Die Konsole darf dabei
weder Fehler noch Warnungen zeigen, auch keine Hinweise von three.js auf veraltete Schnittstellen.
