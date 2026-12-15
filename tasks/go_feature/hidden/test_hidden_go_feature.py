"""Verborgene Abnahme (Go): alle Testfälle des Pakets stunden, jeder als eigener pytest-Test."""
import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
NAMES = [
    "TestLesen", "TestLesenFehler", "TestAuswerten", "TestTabelle", "TestLauf",
    "TestHiddenUeberstundenEinzelneWoche", "TestHiddenWochenWerdenEinzelnGerechnet", "TestHiddenGenauSollKeineUeberstunden",
    "TestHiddenSollNullWieAuswerten", "TestHiddenAuswertenHatKeineUeberstunden", "TestHiddenNegativesSollIstFehler",
    "TestHiddenJahreswechselIsoWoche", "TestHiddenNachtschichtZaehltInWocheDesBeginns", "TestHiddenPauseZaehltNichtMit",
    "TestHiddenSonntagUndMontagGetrennt", "TestHiddenTabelleMitUeberstundenSpalte", "TestHiddenTabelleMitSollNullGleichTabelle",
    "TestHiddenTabelleNullUeberstundenAlsNull", "TestHiddenLaufSollMitKommaUndPunkt", "TestHiddenLaufSollHalbeStunden",
    "TestHiddenLaufSollRundetAufMinuten", "TestHiddenLaufOhneOptionWieBisher", "TestHiddenLaufUngueltigesSoll",
]
_cache: dict = {}


def results() -> dict[str, tuple[bool, str]]:
    if not _cache:
        env = {**os.environ, "GOCACHE": str(ROOT / ".gocache"), "GOPATH": str(ROOT / ".gopath"),
               "GOTOOLCHAIN": "local", "GOFLAGS": "", "CGO_ENABLED": "0", "GO111MODULE": "on"}
        proc = subprocess.run(["go", "test", "-json", "-count=1", "./..."], cwd=ROOT, env=env,
                              capture_output=True, text=True, timeout=300)
        out: dict[str, list[str]] = {}
        status: dict[str, str] = {}
        for line in proc.stdout.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            name = ev.get("Test")
            if not name:
                continue
            if ev.get("Action") == "output":
                out.setdefault(name, []).append(ev.get("Output", ""))
            elif ev.get("Action") in ("pass", "fail", "skip"):
                status[name] = ev["Action"]
        _cache.update({n: (status.get(n) == "pass", "".join(out.get(n, []))) for n in set(NAMES) | set(status)})
        _cache["__runner__"] = (False, proc.stdout[-3000:] + proc.stderr[-3000:])
    return _cache


@pytest.mark.parametrize("name", NAMES)
def test_go_case(name):
    ok, log = results().get(name, (False, results()["__runner__"][1]))
    assert ok, f"{name} nicht grün:\n{log}"
