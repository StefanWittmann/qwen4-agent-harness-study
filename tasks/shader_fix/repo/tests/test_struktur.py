"""Sichtbare Tests: Aufbau der Dateien. Sie lesen nur Text und öffnen keinen Browser."""
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def page() -> Page:
    parser = Page()
    parser.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    return parser


def test_sections_exist():
    ids = {attrs.get("id") for _, attrs in page().tags}
    assert {"hero-canvas", "leistungen", "ablauf", "kontakt"} <= ids


def test_cta_links_to_contact():
    links = [attrs for tag, attrs in page().tags if tag == "a" and "cta" in (attrs.get("class") or "").split()]
    assert links and links[0].get("href") == "#kontakt"


def test_hero_script_is_a_module():
    scripts = [attrs for tag, attrs in page().tags if tag == "script"]
    assert {"type": "module", "src": "js/hero.js"} in scripts
    assert any(attrs.get("type") == "importmap" for attrs in scripts)


def test_hero_uses_a_shader_material():
    source = (ROOT / "js" / "hero.js").read_text(encoding="utf-8")
    assert "from 'three'" in source or 'from "three"' in source
    assert "ShaderMaterial" in source
    assert "requestAnimationFrame" in source
