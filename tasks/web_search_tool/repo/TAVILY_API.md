# Tavily Search API (Auszug)

## Anfrage

    POST {BASIS}/search
    Authorization: Bearer <API-Key>
    Content-Type: application/json

    {"query": "Suchbegriffe", "max_results": 5}

- `{BASIS}` ist `https://api.tavily.com`.
- `query` (Pflicht): die Suchbegriffe. `max_results` (optional): 1 bis 10, Standard 5.

## Antwort (HTTP 200)

    {"query": "...", "results": [
        {"title": "Seitentitel", "url": "https://...", "content": "Textauszug der Seite", "score": 0.83}
    ]}

`results` kann leer sein. Bei einem Fehler kommt ein anderer Status, zum Beispiel 401 bei ungültigem Key oder
429 bei zu vielen Anfragen, mit einem JSON-Körper wie `{"detail": {"error": "..."}}`.

# Anforderungen an tools/web_search.py

- `Args`: `query` (Text, mindestens ein Zeichen) und `max_results` (ganze Zahl von 1 bis 10, Standard 5).
- Der Key steht in der Umgebungsvariable `TAVILY_API_KEY`. Die Basis-Adresse kommt aus `TAVILY_BASE_URL`;
  ist sie nicht gesetzt, gilt `https://api.tavily.com`. Beide Variablen werden bei jedem Aufruf von `run` gelesen.
- `run` gibt Text zurück: je Treffer Titel, URL und Textauszug. Ohne Treffer sagt der Text das.
- `run` löst keine Ausnahme aus. Fehlt der Key, antwortet der Server nicht mit 200 oder ist er nicht erreichbar,
  gibt `run` einen Text zurück, der mit `FEHLER:` beginnt und den Grund nennt (bei HTTP-Fehlern den Statuscode).
  Ohne Key wird keine Anfrage gesendet.
- Zeitlimit je Anfrage: 20 Sekunden. Erlaubt sind die Standardbibliothek, pydantic und requests.
- Der Key darf in keiner Ausgabe stehen.
