"""Baut die Konfiguration eines Dienstes aus Standardwerten, eigenen Angaben und Umgebungsvariablen."""
from confy.interp import interpolate
from confy.merge import deep_merge

DEFAULTS = {
    "mode": "${MODE:-dev}",
    "db": {"hosts": ["localhost"], "port": 5432, "user": "app", "password": "${DB_PASSWORD}"},
    "cache": {"ttl": 300, "backend": {"kind": "memory", "size": 1000}},
}


def load(overrides: dict | None = None, env: dict[str, str] | None = None) -> dict:
    """Standardwerte, darüber overrides, danach Platzhalter aus env ersetzt. Jeder Aufruf ist unabhängig."""
    return interpolate(deep_merge(DEFAULTS, overrides or {}), env or {})
