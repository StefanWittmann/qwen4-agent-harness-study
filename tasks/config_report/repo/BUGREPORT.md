# Fehlermeldungen

## 1. Einstellungen wandern zwischen Aufrufen (Meldung von Team Deploy)

Unser Dienst ruft `load()` zweimal auf: erst für die Staging-Umgebung mit eigenen Datenbank-Hosts und Port 6000,
dann ohne eigene Angaben für die lokale Umgebung. Die lokale Konfiguration enthält danach Port 6000 und die
Staging-Hosts. Ein Kollege hat außerdem an der zurückgegebenen Konfiguration einen Host angehängt
(`cfg["db"]["hosts"].append(...)`), und der steht seitdem in jeder neuen Konfiguration des Prozesses.

## 2. Standardwert mit Sonderzeichen wird nicht eingesetzt (Meldung von Team Daten)

In unserer Konfiguration steht `${DB_URL:-postgres://localhost:5432/app}`. Ist `DB_URL` nicht gesetzt, bleibt der
ganze Ausdruck wörtlich stehen, statt dass der Standardwert eingesetzt wird. Mit einfachen Standardwerten wie
`${MODE:-dev}` klappt es.

## 3. "None" als Passwort (Meldung aus dem Betrieb)

Nach einem Deployment ohne gesetztes `DB_PASSWORD` hat sich der Dienst mit dem Passwort `None` an der Datenbank
angemeldet. Erwartet hätten wir einen Abbruch beim Laden mit einer klaren Fehlermeldung, die den Namen der
fehlenden Variable nennt.
