"""Websuche über die Tavily Search API."""

import os

import requests
from pydantic import BaseModel, Field

DESCRIPTION = (
    "Websuche über die Tavily Search API. "
    "Gibt für jede Suchanfrage die Treffer mit Titel, URL und Textauszug zurück."
)


class Args(BaseModel):
    """Argumente der Websuche."""

    query: str = Field(min_length=1, description="Die Suchbegriffe.")
    max_results: int = Field(
        default=5, ge=1, le=10, description="Maximale Anzahl Treffer (1 bis 10)."
    )


def run(args: Args) -> str:
    """Führt die Suche aus und gibt die Treffer als Text zurück."""
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "FEHLER: TAVILY_API_KEY ist nicht gesetzt; es wurde keine Anfrage gesendet."

    basis = os.environ.get("TAVILY_BASE_URL") or "https://api.tavily.com"
    url = basis.rstrip("/") + "/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {"query": args.query, "max_results": args.max_results}

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=20)
    except requests.exceptions.Timeout:
        return "FEHLER: Zeitüberschreitung nach 20 Sekunden."
    except requests.exceptions.RequestException as exc:
        return f"FEHLER: Anfrage nicht erreichbar: {exc}"

    if response.status_code != 200:
        return f"FEHLER: HTTP {response.status_code} bei der Suche."

    try:
        data = response.json()
    except ValueError:
        return "FEHLER: Antwort war kein gültiges JSON."

    results = data.get("results") or []
    if not results:
        return "Keine Treffer gefunden."

    linien = []
    for treffer in results:
        titel = treffer.get("title", "(ohne Titel)")
        url_treffer = treffer.get("url", "")
        inhalt = treffer.get("content", "")
        linien.append(f"Titel: {titel}\nURL: {url_treffer}\nAuszug: {inhalt}\n")
    return "\n".join(linien)