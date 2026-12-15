"""Ausleihen, Verlängern und Zurückgeben."""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from ausleihe import konfig
from ausleihe.fristen import faelligkeit
from ausleihe.gebuehren import gesamtgebuehr, posten
from ausleihe.medien import Medium
from ausleihe.mitglieder import Mitglied


class AusleiheAbgelehnt(Exception):
    pass


@dataclass
class Ausleihe:
    signatur: str
    mitglied: str
    ausgeliehen: date
    faellig: date
    rueckgabe: date | None = None
    verlaengerungen: int = 0


def gesperrt(mitglied: Mitglied) -> bool:
    return mitglied.offene_gebuehren >= konfig.KONTO_SPERRE_AB


class Verwaltung:
    def __init__(self, medien: Iterable[Medium], mitglieder: Iterable[Mitglied],
                 ausleihen: Iterable[Ausleihe] = ()):
        self.medien = {m.signatur: m for m in medien}
        self.mitglieder = {m.nummer: m for m in mitglieder}
        self.ausleihen = list(ausleihen)

    def offene(self, nummer: str | None = None) -> list[Ausleihe]:
        return [a for a in self.ausleihen
                if a.rueckgabe is None and (nummer is None or a.mitglied == nummer)]

    def _offen(self, signatur: str) -> Ausleihe | None:
        return next((a for a in self.offene() if a.signatur == signatur), None)

    def verleihen(self, signatur: str, nummer: str, heute: date) -> Ausleihe:
        medium = self.medien[signatur]
        mitglied = self.mitglieder[nummer]
        if self._offen(signatur):
            raise AusleiheAbgelehnt(f"{signatur} ist schon verliehen")
        if gesperrt(mitglied):
            raise AusleiheAbgelehnt(f"Konto {nummer} ist gesperrt")
        if len(self.offene(nummer)) >= konfig.HOECHSTZAHL[mitglied.kategorie]:
            raise AusleiheAbgelehnt(f"Konto {nummer} hat schon {konfig.HOECHSTZAHL[mitglied.kategorie]} Medien")
        ausleihe = Ausleihe(signatur, nummer, heute, faelligkeit(heute, medium.art))
        self.ausleihen.append(ausleihe)
        return ausleihe

    def verlaengern(self, signatur: str, heute: date) -> Ausleihe:
        ausleihe = self._offen(signatur)
        if ausleihe is None:
            raise AusleiheAbgelehnt(f"{signatur} ist nicht verliehen")
        if ausleihe.verlaengerungen >= konfig.MAX_VERLAENGERUNGEN:
            raise AusleiheAbgelehnt(f"{signatur} wurde schon {konfig.MAX_VERLAENGERUNGEN}-mal verlängert")
        if gesperrt(self.mitglieder[ausleihe.mitglied]):
            raise AusleiheAbgelehnt(f"Konto {ausleihe.mitglied} ist gesperrt")
        ausleihe.faellig = faelligkeit(heute, self.medien[signatur].art)
        ausleihe.verlaengerungen += 1
        return ausleihe

    def zurueckgeben(self, signatur: str, heute: date) -> tuple[Ausleihe, int]:
        """Gibt die Ausleihe und die fällige Gebühr in Cent zurück."""
        ausleihe = self._offen(signatur)
        if ausleihe is None:
            raise AusleiheAbgelehnt(f"{signatur} ist nicht verliehen")
        ausleihe.rueckgabe = heute
        kategorie = self.mitglieder[ausleihe.mitglied].kategorie
        return ausleihe, gesamtgebuehr([posten(ausleihe, self.medien[signatur].art)], kategorie)
