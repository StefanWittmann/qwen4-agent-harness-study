"""Verborgene Abnahme: die Seite in Chrome laden und prüfen, was nur der Browser zeigt."""
import pytest

from browser_probe import probe

SELECT = ("h1", "a.cta", "nav", "#leistungen", "#kontakt", "#kontakt form", "footer")


@pytest.fixture(scope="module")
def desktop():
    return probe(".", width=1280, height=800, select=SELECT)


@pytest.fixture(scope="module")
def phone():
    return probe(".", width=390, height=844, select=SELECT)


def hero(report):
    assert len(report["canvases"]) == 1, f"Erwartet ist genau ein Canvas, gefunden: {len(report['canvases'])}"
    return report["canvases"][0]


def item(report, selector):
    return next(s for s in report["selected"] if s["selector"] == selector)


def test_console_has_no_errors(desktop, phone):
    for name, report in (("Desktop", desktop), ("Telefon", phone)):
        assert report["errors"] == [], f"{name}: Fehler in der Browser-Konsole:\n" + "\n".join(report["errors"])


def test_console_has_no_warnings(desktop):
    assert desktop["warnings"] == [], "Warnungen in der Browser-Konsole:\n" + "\n".join(desktop["warnings"])


def test_canvas_fills_the_hero(desktop, phone):
    for name, report, width, height in (("Desktop", desktop, 1280, 480), ("Telefon", phone, 390, 506)):
        canvas = hero(report)
        assert canvas["shown"], f"{name}: Der Canvas ist nicht sichtbar."
        assert canvas["width"] >= width and canvas["height"] >= height, \
            f"{name}: Canvas zu klein: {canvas['width']}x{canvas['height']}, nötig mindestens {width}x{height}"


def test_canvas_shows_a_gradient(desktop):
    canvas = hero(desktop)
    assert canvas["readable"], "Der Canvas lässt sich nicht auslesen."
    assert canvas["colors"] >= 8, f"Der Canvas ist (fast) einfarbig: {canvas['colors']} Farbe(n). Der Shader zeichnet nichts."


def test_canvas_is_animated(desktop):
    canvas = hero(desktop)
    assert canvas.get("moved", 0) >= 0.05, f"Das Bild steht still: nach 1 s haben sich {canvas.get('moved', 0):.0%} der Punkte geändert."


@pytest.mark.parametrize("selector", ["h1", "a.cta"])
def test_hero_content_is_in_front(desktop, phone, selector):
    for name, report in (("Desktop", desktop), ("Telefon", phone)):
        found = item(report, selector)
        assert found["found"] and found["shown"], f"{name}: {selector} ist nicht sichtbar."
        assert found["covered_by"] is None, f"{name}: {selector} wird von {found['covered_by']} verdeckt."
        assert found["text"], f"{name}: {selector} hat keinen Text."


@pytest.mark.parametrize("selector", ["nav", "#leistungen", "#kontakt", "#kontakt form", "footer"])
def test_sections_are_visible(desktop, selector):
    found = item(desktop, selector)
    assert found["found"] and found["shown"], f"{selector} ist nicht sichtbar."


def test_phone_has_no_horizontal_scroll(phone):
    assert phone["viewport"]["width"] == 390
    assert phone["scroll_width"] <= 390, f"Die Seite ist auf dem Telefon {phone['scroll_width']} px breit."
