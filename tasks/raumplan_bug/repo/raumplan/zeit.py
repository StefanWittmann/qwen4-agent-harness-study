"""Uhrzeiten als Minuten seit Mitternacht."""


def parse(text: str) -> int:
    """ "09:30" -> 570. Erlaubt sind 00:00 bis 24:00."""
    stunden, minuten = text.strip().split(":")
    wert = int(stunden) * 60 + int(minuten)
    if not (0 <= int(minuten) < 60 and 0 <= wert <= 24 * 60):
        raise ValueError(f"ungültige Uhrzeit: {text}")
    return wert


def fmt(minuten: int) -> str:
    """570 -> "09:30"."""
    return f"{minuten // 60:02d}:{minuten % 60:02d}"
