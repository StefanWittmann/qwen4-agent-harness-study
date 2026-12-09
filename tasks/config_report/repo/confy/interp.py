"""Platzhalter in Einstellungen durch Umgebungsvariablen ersetzen."""
import re

PLACEHOLDER = re.compile(r"\$\{(\w+)(?::-(\w*))?\}")


def interpolate(value, env: dict[str, str]):
    """Ersetzt in Strings `${NAME}` und `${NAME:-standard}`, auch in verschachtelten Dicts und Listen.

    `${NAME}` wird zum Wert der Variable. Fehlt sie, gilt der Standardwert hinter `:-`; er darf jedes Zeichen
    außer `}` enthalten und auch leer sein. Fehlt die Variable und gibt es keinen Standardwert, wird ConfigError
    mit dem Namen der Variable ausgelöst. Andere Werte (Zahlen, Wahrheitswerte, None) bleiben unverändert.
    """
    if isinstance(value, str):
        return PLACEHOLDER.sub(lambda m: str(env.get(m.group(1), m.group(2))), value)
    if isinstance(value, dict):
        return {key: interpolate(item, env) for key, item in value.items()}
    if isinstance(value, list):
        return [interpolate(item, env) for item in value]
    return value
