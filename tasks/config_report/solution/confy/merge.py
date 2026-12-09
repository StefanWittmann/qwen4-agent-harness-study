"""Zusammenführen verschachtelter Einstellungen."""
import copy


def deep_merge(base: dict, override: dict) -> dict:
    """Legt override über base und gibt das Ergebnis zurück.

    Verschachtelte Dicts werden schlüsselweise zusammengeführt, alle anderen Werte (auch Listen) ersetzt.
    Weder base noch override werden verändert, und das Ergebnis teilt keine veränderlichen Werte mit ihnen.
    """
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result
