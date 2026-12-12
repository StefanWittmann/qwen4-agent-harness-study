"""Websuche über die Tavily-API."""
import os

import requests
from pydantic import BaseModel, Field

DESCRIPTION = "Sucht im Web und gibt Treffer mit Titel, URL und Textauszug zurück."


class Args(BaseModel):
    query: str = Field(min_length=1, description="Suchbegriffe")
    max_results: int = Field(default=5, ge=1, le=10, description="Zahl der Treffer")


def run(args: Args) -> str:
    key = os.environ.get("TAVILY_API_KEY")
    if not key:
        return "FEHLER: TAVILY_API_KEY ist nicht gesetzt."
    base = os.environ.get("TAVILY_BASE_URL") or "https://api.tavily.com"
    try:
        resp = requests.post(f"{base.rstrip('/')}/search", timeout=20, headers={"Authorization": f"Bearer {key}"},
                             json={"query": args.query, "max_results": args.max_results})
    except requests.RequestException as exc:
        return f"FEHLER: Server nicht erreichbar ({type(exc).__name__})"
    if resp.status_code != 200:
        return f"FEHLER: HTTP {resp.status_code}"
    results = resp.json().get("results") or []
    if not results:
        return f"Keine Treffer für '{args.query}'."
    return "\n\n".join(f"{i}. {r.get('title', '')}\n{r.get('url', '')}\n{(r.get('content') or '')[:500]}"
                       for i, r in enumerate(results, 1))
