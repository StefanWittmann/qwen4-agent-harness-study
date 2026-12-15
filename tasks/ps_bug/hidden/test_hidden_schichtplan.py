"""Verborgene Abnahme Schichtplan: jeder Pester-Fall ist ein eigener pytest-Fall."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent
DATEI = WURZEL / "HiddenSchichtplan.Tests.ps1"
NAMEN = re.findall(r"^\s*It\s+'([^']+)'", DATEI.read_text(encoding="utf-8"), re.M)
_cache: dict = {}


def _lauf() -> dict:
    """Pester genau einmal je Sitzung starten; Ergebnis: {Testname: Result} oder {'__fehler__': Text}."""
    if _cache:
        return _cache
    with tempfile.TemporaryDirectory() as tmp:
        ziel = Path(tmp) / "ergebnis.json"
        skript = (
            "$c = New-PesterConfiguration; $c.Run.Path = $env:PS_HIDDEN; $c.Run.PassThru = $true; "
            "$c.Output.Verbosity = 'None'; $r = Invoke-Pester -Configuration $c; "
            "$r.Tests | ForEach-Object { [pscustomobject]@{ Name = $_.Name; Result = [string]$_.Result } } "
            "| ConvertTo-Json -Compress | Set-Content -Path $env:PS_OUT -Encoding utf8; "
            "if ($r.FailedContainersCount -gt 0) { exit 3 }"
        )
        import os
        env = {**os.environ, "PS_HIDDEN": str(DATEI), "PS_OUT": str(ziel)}
        try:
            p = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", skript], cwd=WURZEL,
                               capture_output=True, text=True, timeout=300, env=env)
            text = ziel.read_text(encoding="utf-8") if ziel.exists() else ""
            daten = json.loads(text) if text.strip() else []
            if isinstance(daten, dict):
                daten = [daten]
            _cache.update({d["Name"]: d["Result"] for d in daten})
            if not _cache:
                _cache["__fehler__"] = (p.stdout + p.stderr)[-2000:] or "keine Ergebnisse"
        except Exception as exc:  # Runner nicht startbar oder Zeitüberschreitung: alle Fälle rot
            _cache["__fehler__"] = repr(exc)
    return _cache


@pytest.mark.parametrize("name", NAMEN)
def test_pester(name):
    ergebnis = _lauf()
    assert "__fehler__" not in ergebnis, ergebnis["__fehler__"]
    assert ergebnis.get(name) == "Passed", f"{name}: {ergebnis.get(name, 'nicht gelaufen')}"
