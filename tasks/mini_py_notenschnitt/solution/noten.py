"""Notenschnitte für ein Zeugnis."""


def schnitt(noten):
    """Durchschnitt der Noten, auf eine Nachkommastelle gerundet. Ohne Noten gibt es keinen Schnitt: None."""
    if not noten:
        return None
    return round(sum(noten) / len(noten), 1)


def zeugnis(klasse):
    """Bildet {name: schnitt} aus {name: [noten]}."""
    return {name: schnitt(noten) for name, noten in klasse.items()}
