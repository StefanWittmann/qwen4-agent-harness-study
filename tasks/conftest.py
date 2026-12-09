"""Gemeinsame Test-Hilfen für die Aufgaben: legacy_harness.py läuft hier ohne Netz und ohne openai-Paket.

Ein gespielter Client liefert pro Runde einen Tool-Aufruf und am Ende einen gültigen Report.
"""
import json
import sys
import types
from types import SimpleNamespace

import pytest

_stub = types.ModuleType("openai")
_stub.OpenAI = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Kein Netz im Test"))
sys.modules.setdefault("openai", _stub)

REPORT = json.dumps({"solved": True, "summary": "s", "root_cause": "r", "verification_output": "v"})


def _turn(content="", calls=()):
    tool_calls = [SimpleNamespace(id=f"call_{i}", function=SimpleNamespace(name=name, arguments=json.dumps(args)))
                  for i, (name, args) in enumerate(calls)]
    message = SimpleNamespace(content=content, tool_calls=tool_calls or None)
    return SimpleNamespace(usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
                           choices=[SimpleNamespace(message=message)])


class FakeClient:
    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.seen.append([dict(m) for m in kwargs["messages"]])
        return self.turns.pop(0) if self.turns else _turn(REPORT)


@pytest.fixture
def legacy(tmp_path, monkeypatch):
    import legacy_harness
    monkeypatch.setattr(legacy_harness, "WORKSPACE", tmp_path)
    return legacy_harness


@pytest.fixture
def play(legacy):
    """play((tool, args), ...) spielt je einen Tool-Aufruf pro Runde und gibt (metrics, tool_ergebnisse) zurück."""
    def _play(*calls):
        client = FakeClient([_turn(calls=[c]) for c in calls])
        metrics = legacy.run_harness("aufgabe", client=client)
        results = [m["content"] for m in client.seen[-1] if m["role"] == "tool"]
        return metrics, results
    return _play
