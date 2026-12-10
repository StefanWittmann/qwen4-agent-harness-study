"""Sichtbare Tests: Aufbau der Dateien nach BRIEF.md. Sie lesen nur Text und öffnen keinen Browser."""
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


def classes(attrs) -> list:
    return (attrs.get("class") or "").split()


def test_document_basics():
    tags = page().tags
    assert any(tag == "html" and attrs.get("lang") == "de" for tag, attrs in tags)
    assert any(tag == "meta" and attrs.get("name") == "viewport" for tag, attrs in tags)
    assert any(tag == "link" and attrs.get("href") == "css/style.css" for tag, attrs in tags)
    assert (ROOT / "css" / "style.css").is_file()


def test_required_elements_exist():
    tags = page().tags
    names = [tag for tag, _ in tags]
    ids = {attrs.get("id") for _, attrs in tags}
    assert {"hero-canvas", "leistungen", "kontakt"} <= ids
    assert all(tag in names for tag in ("nav", "h1", "form", "footer"))
    assert any(tag == "canvas" and attrs.get("id") == "hero-canvas" for tag, attrs in tags)


def test_cta_links_to_contact():
    links = [attrs for tag, attrs in page().tags if tag == "a" and "cta" in classes(attrs)]
    assert links and links[0].get("href") == "#kontakt"


def test_scripts_follow_the_brief():
    scripts = [attrs for tag, attrs in page().tags if tag == "script"]
    assert any(attrs.get("type") == "importmap" for attrs in scripts)
    assert any(attrs.get("type") == "module" and attrs.get("src") == "js/hero.js" for attrs in scripts)


def test_nothing_is_loaded_from_other_servers():
    for tag, attrs in page().tags:
        if tag in ("script", "link", "img"):
            assert not (attrs.get("src") or attrs.get("href") or "").startswith(("http:", "https:", "//")), attrs


def test_hero_uses_a_shader_material():
    source = (ROOT / "js" / "hero.js").read_text(encoding="utf-8")
    assert "from 'three'" in source or 'from "three"' in source
    assert "ShaderMaterial" in source
