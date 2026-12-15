"""Verborgene Abnahme: Jeder Fall des nativen Node-Tests wird ein eigener pytest-Fall."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent
NATIVE = "hidden_rechnung.test.mjs"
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
    "parseBetrag", "formatBetrag", "prozentVon glatt", "prozentVon rundet 0,5 Cent auf",
    "prozentVon rundet unter 0,5 ab", "prozentVon rundet knapp unter 0,5 ab", "prozentVon 1 Cent bei 50 %",
    "prozentVon 1 Cent bei 49,99 %", "prozentVon negativ rundet von null weg", "prozentVon negativ glatt",
    "prozentVon negativ unter 0,5", "prozentVon Null", "prozentVon großer Betrag exakt",
    "Mengenrabatt mit halbem Cent", "kein Rabatt unter 10 Stück", "Gutschrift: negativer Preis, Rabatt von null weg",
    "Steuer gerundet in der Summe", "Steuer wird je Satz auf die Summe berechnet", "Skonto rundet kaufmännisch",
    "Gutschrift in der Summe", "Mischung aus Rechnung und Gutschrift", "Rechnungstext mit Skonto",
    "Rechnungstext ohne Skonto",
]


@pytest.mark.parametrize("name", NAMEN)
def test_fall(name):
    faelle, rc = _lauf()
    assert faelle, "Node-Runner lieferte keine Ergebnisse (Fehler beim Laden?)"
    assert faelle.get(name) is True, f"Fall nicht bestanden oder nicht ausgeführt: {name}"
