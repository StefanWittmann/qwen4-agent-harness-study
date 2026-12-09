"""Platzhalter in Einstellungen durch Umgebungsvariablen ersetzen."""
import re

from confy.errors import ConfigError

PLACEHOLDER = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")


def _replace(match: re.Match, env: dict[str, str]) -> str:
    name, default = match.group(1), match.group(2)
    if name in env:
        return str(env[name])
    if default is None:
        raise ConfigError(f"Variable {name} ist nicht gesetzt und hat keinen Standardwert")
    return default


def interpolate(value, env: dict[str, str]):
    if isinstance(value, str):
        return PLACEHOLDER.sub(lambda m: _replace(m, env), value)
    if isinstance(value, dict):
        return {key: interpolate(item, env) for key, item in value.items()}
    if isinstance(value, list):
        return [interpolate(item, env) for item in value]
    return value
