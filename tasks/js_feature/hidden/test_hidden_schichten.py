"""Verborgene Abnahme: Jeder Fall des nativen Node-Tests wird ein eigener pytest-Fall."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent
NATIVE = "hidden_schichten.test.mjs"
_cache = {}


def _lauf():
    if "r" not in _cache:
        try:
            p = subprocess.run(["node", "--test", "--test-reporter=tap", NATIVE], cwd=ROOT,
                               capture_output=True, text=True, timeout=300)
            out, rc = p.stdout, p.returncode
        except Exception as e:  # Runner nicht startbar
            out, rc = "", -1
        faelle = {}
        for m in re.finditer(r"^(ok|not ok) \d+ - (.+?)(?: # .*)?$", out, re.M):
            faelle.setdefault(m.group(2).strip(), m.group(1) == "ok")
        _cache["r"] = (faelle, rc)
    return _cache["r"]


NAMEN = [
    "alt: parseZeit und formatDauer",
    "alt: Schicht über Mitternacht",
    "alt: leseSchichten Zeilennummer",
    "alt: Bericht ohne Option hat kein Nachtfeld",
    "alt: formatBericht ohne Nachtfeld",
    "nacht: reine Tagschicht",
    "nacht: Tagschicht bis 22:00",
    "nacht: Beginn 22:00 zählt, 06:00 Ende zählt nicht mehr",
    "nacht: Nachtschicht mit Pause",
    "nacht: Spätschicht über Mitternacht, Pause vom Tag",
    "nacht: Pause größer als Tagesanteil mindert die Nacht",
    "nacht: Frühschicht beginnt in der Nacht",
    "nacht: Schicht nach Mitternacht am selben Tag",
    "nacht: Schicht von 21:00 bis 23:00",
    "nacht: 24-Stunden-Schicht",
    "nacht: Pause größer als alles ist nie negativ",
    "nacht: ganze Pause in der Nachtschicht",
    "bericht: Option summiert Nachtminuten je Person",
    "bericht: Person mit mehreren Schichten summiert",
    "bericht: Option false verhält sich wie ohne",
    "bericht: Option verändert Stunden nicht",
    "format: Spalte Nacht",
    "format: leere Liste liefert nur die alte Kopfzeile",
]


@pytest.mark.parametrize("name", NAMEN)
def test_fall(name):
    faelle, rc = _lauf()
    assert faelle, "Node-Runner lieferte keine Ergebnisse (Fehler beim Laden?)"
    assert faelle.get(name) is True, f"Fall nicht bestanden oder nicht ausgeführt: {name}"
