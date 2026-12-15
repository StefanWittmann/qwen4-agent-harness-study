"""Verborgene Abnahme: Jeder Fall des nativen Node-Tests wird ein eigener pytest-Fall."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent
NATIVE = "hidden_seiten.test.mjs"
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
    "zweite Seite",
    "Seitenzahl",
    "Bereich erste Seite",
    "Bereich zweite Seite",
    "Bereich volle letzte Seite",
    "Bereich angebrochene letzte Seite",
    "Bereich kurze Liste",
    "Bereich passt zu seite()",
]


@pytest.mark.parametrize("name", NAMEN)
def test_fall(name):
    faelle, rc = _lauf()
    assert faelle, "Node-Runner lieferte keine Ergebnisse (Fehler beim Laden?)"
    assert faelle.get(name) is True, f"Fall nicht bestanden oder nicht ausgeführt: {name}"
