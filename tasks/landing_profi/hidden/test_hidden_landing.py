"""Verborgene Abnahme der Landing Page: in Chrome laden und bedienen, am Desktop (1280 px) und am Telefon (390 px)."""
import re
from pathlib import Path

import pytest

from browser_probe import probe

WURZEL = Path(__file__).resolve().parent
FELDER = ("name", "email", "nachricht", "datenschutz")

# Hilfen für alle Skripte: zusehen = sichtbar samt aller Vorfahren; bedienbar = an seiner Stelle auch wirklich oben.
HILFEN = r"""
const q = (s) => document.querySelector(s), qa = (s) => [...document.querySelectorAll(s)];
const zusehen = (el) => {
  if (!el || !box(el).shown) return false;
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const s = getComputedStyle(e);
    if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false;
  }
  return true;
};
const bedienbar = (el) => {
  if (!zusehen(el)) return false;
  el.scrollIntoView({ block: 'center', behavior: 'instant' });
  const r = el.getBoundingClientRect(), oben = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
  return !!oben && (oben === el || el.contains(oben) || oben.contains(el));
};
const preise = () => qa('#preise article.tarif').map((t) => ((t.querySelector('.preis') || {}).textContent || '').trim().replace(/\s+/g, ' '));
const lage = (s) => qa(s).slice(0, 2).map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y)]; });
const hoehe = (el) => (el ? Math.round(el.getBoundingClientRect().height) : 0);
"""

SEITE = HILFEN + r"""
const out = {};
out.lang = document.documentElement.lang;
out.beschreibung = (q('meta[name="description"]') || {}).content || '';
out.viewport = !!q('meta[name="viewport"]');
out.h1 = qa('h1').length;
out.nav = qa('#hauptmenue a').map((a) => [a.textContent.trim(), a.getAttribute('href')]);
out.nav_sichtbar = qa('#hauptmenue a').length > 0 && qa('#hauptmenue a').every(zusehen);
out.knopf = (() => { const k = q('#menue-knopf'); return k ? { tag: k.tagName, controls: k.getAttribute('aria-controls'), expanded: k.getAttribute('aria-expanded'), sichtbar: zusehen(k), hoehe: hoehe(k) } : null; })();
out.abschnitte = Object.fromEntries(['funktionen', 'preise', 'faq', 'kontakt'].map((id) => { const el = document.getElementById(id); return [id, !!el && el.tagName === 'SECTION' && zusehen(el)]; }));
out.cta = (() => { const a = q('a.cta'); return a ? { text: a.textContent.trim(), href: a.getAttribute('href'), sichtbar: bedienbar(a), hoehe: hoehe(a) } : null; })();
out.karten = qa('#funktionen article.karte').map((k) => !!k.querySelector('h3') && !!k.querySelector('p'));
out.karten_lage = lage('#funktionen article.karte');
out.tarife = qa('#preise article.tarif').map((t) => ({ name: t.dataset.tarif || '', empfohlen: t.classList.contains('empfohlen'), h3: !!t.querySelector('h3'), leistungen: t.querySelectorAll('li').length, link: !!t.querySelector('a[href="#kontakt"]') }));
out.tarife_lage = lage('#preise article.tarif');
out.hervorgehoben = (() => {
  const a = q('#preise article.tarif[data-tarif="start"]'), b = q('#preise article.tarif[data-tarif="team"]');
  if (!a || !b) return false;
  const stil = (e) => { const s = getComputedStyle(e); return [s.borderTopColor, s.borderTopWidth, s.backgroundColor, s.backgroundImage, s.boxShadow, s.transform, s.outlineStyle, s.color].join('|'); };
  return stil(a) !== stil(b);
})();
out.preise_start = preise();
const schalter = q('#abrechnung-jaehrlich');
out.schalter = schalter ? { typ: schalter.type, an: schalter.checked, label: ((q('label[for="abrechnung-jaehrlich"]') || {}).textContent || '').trim() } : null;
if (schalter) { schalter.click(); await wait(200); out.preise_jahr = preise(); schalter.click(); await wait(200); out.preise_monat = preise(); }
out.fragen = qa('#faq details').map((d) => ({ summary: !!d.querySelector('summary'), offen: d.open }));
const erste = q('#faq details summary');
if (erste) { erste.click(); await wait(150); out.frage_offen = q('#faq details').open; }
out.bilder_ohne_alt = qa('img').filter((i) => !i.hasAttribute('alt')).length;
out.dateien = { css: !!q('link[rel~="stylesheet"][href$="css/style.css"]'), js: !!q('script[src$="js/main.js"]') };
out.fuss = (q('footer') || {}).innerText || '';
out.impressum = qa('footer a').some((a) => /impressum/i.test(a.textContent));
out.labels = Object.fromEntries(['name', 'email', 'nachricht', 'datenschutz'].map((id) => [id, !!q(`label[for="${id}"]`)]));
out.schrift = parseFloat(getComputedStyle(q('main p') || q('p') || document.body).fontSize);
out.absenden = (() => { const b = q('#kontaktformular button[type="submit"]'); return b ? { text: b.textContent.trim(), hoehe: hoehe(b) } : null; })();
return out;
"""

FORMULAR = HILFEN + r"""
const out = {}, f = q('#kontaktformular'), erfolg = q('#formular-erfolg');
if (!f) return { fehlt: true };
const zustand = () => Object.fromEntries(['name', 'email', 'nachricht', 'datenschutz'].map((id) => {
  const feld = q('#' + id), m = q('#fehler-' + id);
  return [id, { ungueltig: !!feld && feld.getAttribute('aria-invalid') === 'true', meldung: !!m && zusehen(m) && m.textContent.trim() !== '', klasse: !!m && m.classList.contains('fehler') }];
}));
const tippe = (id, text) => { const e = q('#' + id); e.value = text; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); };
const sende = async () => { f.querySelector('button[type="submit"]').click(); await wait(250); };
out.felder = Object.fromEntries(['name', 'email', 'nachricht', 'datenschutz'].map((id) => { const e = q('#' + id); return [id, e ? [e.tagName, e.type, e.getAttribute('name')] : null]; }));
out.vorher = { formular: zusehen(f), erfolg: zusehen(erfolg), erfolg_da: !!erfolg, novalidate: f.noValidate };
await sende();
out.leer = zustand(); out.leer_erfolg = zusehen(erfolg); out.leer_formular = zusehen(f);
tippe('name', 'Erika Muster'); tippe('email', 'erika@'); tippe('nachricht', 'zu kurz'); q('#datenschutz').click();
await sende();
out.teil = zustand(); out.teil_erfolg = zusehen(erfolg);
tippe('email', 'erika@example.org'); tippe('nachricht', 'Wir sind zwölf Leute und suchen eine Zeiterfassung.');
await sende();
out.gut = { formular: zusehen(f), erfolg: zusehen(erfolg), text: erfolg ? erfolg.textContent.trim().replace(/\s+/g, ' ') : '', adresse: location.pathname + location.search };
return out;
"""

MENUE = HILFEN + r"""
const out = {}, knopf = q('#menue-knopf'), links = () => qa('#hauptmenue a');
if (!knopf) return { fehlt: true };
const lage_jetzt = () => ({ expanded: knopf.getAttribute('aria-expanded'), links: links().length > 0 && links().every(bedienbar), keiner: links().every((a) => !bedienbar(a)) });
out.knopf = bedienbar(knopf); out.knopf_hoehe = hoehe(knopf);
out.start = lage_jetzt();
knopf.scrollIntoView({ block: 'center', behavior: 'instant' }); knopf.click(); await wait(500); out.offen = lage_jetzt();
knopf.scrollIntoView({ block: 'center', behavior: 'instant' }); knopf.click(); await wait(500); out.zu = lage_jetzt();
knopf.scrollIntoView({ block: 'center', behavior: 'instant' }); knopf.click(); await wait(500);
const erster = links()[0]; if (erster) { erster.click(); await wait(500); }
out.nach_link = lage_jetzt();
out.karten_lage = lage('#funktionen article.karte'); out.tarife_lage = lage('#preise article.tarif');
out.cta_hoehe = hoehe(q('a.cta')); out.absenden_hoehe = hoehe(q('#kontaktformular button[type="submit"]'));
return out;
"""


def bericht(width, height, act):
    r = probe(".", width=width, height=height, act=act, timeout=40)
    assert "act_error" not in r, f"Das Prüfskript ist an der Seite gescheitert: {r.get('act_error')}"
    return r


@pytest.fixture(scope="module")
def desktop():
    return bericht(1280, 800, SEITE)


@pytest.fixture(scope="module")
def formular():
    return bericht(1280, 800, FORMULAR)


@pytest.fixture(scope="module")
def telefon():
    return bericht(390, 844, MENUE)


def test_01_drei_dateien_und_nichts_aus_dem_netz(desktop):
    for pfad in ("index.html", "css/style.css", "js/main.js"):
        assert (WURZEL / pfad).is_file(), f"{pfad} fehlt."
    assert desktop["act"]["dateien"] == {"css": True, "js": True}, "index.html bindet css/style.css und js/main.js nicht ein."
    fremd = re.compile(r"""(?:src|href)\s*=\s*["'](?:https?:)?//|url\(\s*["']?(?:https?:)?//|@import\s+["'](?:https?:)?//""", re.I)
    for pfad in ("index.html", "css/style.css"):
        treffer = fremd.findall((WURZEL / pfad).read_text(encoding="utf-8", errors="replace"))
        assert not treffer, f"{pfad} lädt Dateien aus dem Netz: {treffer[:3]}"
    assert not re.search(r"""(?:fetch|import)\s*\(\s*["'`](?:https?:)?//|\bfrom\s+["'](?:https?:)?//""", (WURZEL / "js/main.js").read_text(encoding="utf-8", errors="replace"))


def test_02_konsole_ist_leer(desktop, telefon, formular):
    for name, r in (("Desktop", desktop), ("Telefon", telefon), ("Formular", formular)):
        assert r["errors"] == [], f"{name}: Fehler in der Konsole:\n" + "\n".join(r["errors"])
        assert r["warnings"] == [], f"{name}: Warnungen in der Konsole:\n" + "\n".join(r["warnings"])


def test_03_kopfdaten(desktop):
    a = desktop["act"]
    assert a["lang"].lower().startswith("de"), f"lang ist {a['lang']!r}"
    assert "Taktwerk" in desktop["title"], f"Titel: {desktop['title']!r}"
    assert 50 <= len(a["beschreibung"]) <= 160, f"Die Beschreibung hat {len(a['beschreibung'])} Zeichen."
    assert a["viewport"], "meta viewport fehlt."
    assert a["h1"] == 1, f"Erwartet ist genau eine h1, gefunden: {a['h1']}"


def test_04_navigation_am_desktop(desktop):
    a = desktop["act"]
    assert a["nav"] == [["Funktionen", "#funktionen"], ["Preise", "#preise"], ["Fragen", "#faq"], ["Kontakt", "#kontakt"]], a["nav"]
    assert a["nav_sichtbar"], "Die Navigation ist am Desktop nicht sichtbar."
    assert a["knopf"] and a["knopf"]["tag"] == "BUTTON" and a["knopf"]["controls"] == "hauptmenue", a["knopf"]
    assert not a["knopf"]["sichtbar"], "Der Menü-Knopf ist am Desktop sichtbar."


def test_05_abschnitte_und_einstieg(desktop):
    a = desktop["act"]
    assert a["abschnitte"] == {"funktionen": True, "preise": True, "faq": True, "kontakt": True}, a["abschnitte"]
    assert a["cta"] and a["cta"]["text"] == "Vorführung anfragen" and a["cta"]["href"] == "#kontakt", a["cta"]
    assert a["cta"]["sichtbar"], "Der Link „Vorführung anfragen“ ist nicht sichtbar oder verdeckt."


def test_06_sechs_karten(desktop):
    karten = desktop["act"]["karten"]
    assert len(karten) == 6 and all(karten), f"Erwartet sind sechs Karten mit h3 und Absatz: {karten}"


def test_07_drei_tarife(desktop):
    tarife = desktop["act"]["tarife"]
    assert [t["name"] for t in tarife] == ["start", "team", "betrieb"], [t["name"] for t in tarife]
    assert [t["empfohlen"] for t in tarife] == [False, True, False], "Nur der Tarif team trägt die Klasse empfohlen."
    for t in tarife:
        assert t["h3"] and t["leistungen"] >= 3 and t["link"], f"Tarif {t['name']}: h3, drei Leistungen oder Link fehlen."
    assert desktop["act"]["hervorgehoben"], "Der empfohlene Tarif sieht aus wie die anderen."


def test_08_preise_monatlich_beim_laden(desktop):
    a = desktop["act"]
    assert a["schalter"] and a["schalter"]["typ"] == "checkbox" and a["schalter"]["an"] is False, a["schalter"]
    assert a["schalter"]["label"] == "Jährlich zahlen (zwei Monate geschenkt)", a["schalter"]["label"]
    assert a["preise_start"] == ["9 € pro Monat", "19 € pro Monat", "49 € pro Monat"], a["preise_start"]


def test_09_preise_umschalten(desktop):
    a = desktop["act"]
    assert a.get("preise_jahr") == ["90 € pro Jahr", "190 € pro Jahr", "490 € pro Jahr"], a.get("preise_jahr")
    assert a.get("preise_monat") == ["9 € pro Monat", "19 € pro Monat", "49 € pro Monat"], a.get("preise_monat")


def test_10_fragen(desktop):
    a = desktop["act"]
    assert len(a["fragen"]) >= 4, f"Erwartet sind mindestens vier Fragen, gefunden: {len(a['fragen'])}"
    assert all(f["summary"] and not f["offen"] for f in a["fragen"]), "Jede Frage braucht ein summary und ist beim Laden zu."
    assert a.get("frage_offen") is True, "Ein Klick auf die erste Frage öffnet sie nicht."


def test_11_fuss_bilder_labels(desktop):
    a = desktop["act"]
    assert "© 2026 Taktwerk" in a["fuss"], a["fuss"]
    assert a["impressum"], "Im Fuß fehlt der Link „Impressum“."
    assert a["bilder_ohne_alt"] == 0, f"{a['bilder_ohne_alt']} Bild(er) ohne alt-Text."
    assert a["labels"] == dict.fromkeys(FELDER, True), f"Labels fehlen: {a['labels']}"
    assert a["schrift"] >= 16, f"Fließtext ist {a['schrift']} px groß."


def test_12_layout_am_desktop_nebeneinander(desktop):
    a = desktop["act"]
    assert desktop["scroll_width"] <= 1280, f"Die Seite ist {desktop['scroll_width']} px breit."
    for name, lage in (("Karten", a["karten_lage"]), ("Tarife", a["tarife_lage"])):
        assert len(lage) == 2 and lage[0][0] < lage[1][0] and abs(lage[0][1] - lage[1][1]) <= 40, f"{name} stehen nicht nebeneinander: {lage}"


def test_13_formular_aufbau(formular):
    a = formular["act"]
    assert not a.get("fehlt"), "#kontaktformular fehlt."
    assert a["felder"] == {"name": ["INPUT", "text", "name"], "email": ["INPUT", "email", "email"],
                           "nachricht": ["TEXTAREA", "textarea", "nachricht"], "datenschutz": ["INPUT", "checkbox", "datenschutz"]}, a["felder"]
    assert a["vorher"] == {"formular": True, "erfolg": False, "erfolg_da": True, "novalidate": True}, a["vorher"]
    assert formular["errors"] == []


def test_14_leeres_formular_zeigt_vier_meldungen(formular):
    a = formular["act"]
    for feld in FELDER:
        assert a["leer"][feld] == {"ungueltig": True, "meldung": True, "klasse": True}, f"{feld}: {a['leer'][feld]}"
    assert a["leer_formular"] and not a["leer_erfolg"], "Ein leeres Formular darf nicht als gesendet gelten."


def test_15_nur_ungueltige_felder_bleiben_markiert(formular):
    a = formular["act"]
    for feld, falsch in (("name", False), ("email", True), ("nachricht", True), ("datenschutz", False)):
        assert a["teil"][feld]["ungueltig"] is falsch and a["teil"][feld]["meldung"] is falsch, f"{feld}: {a['teil'][feld]}"
    assert not a["teil_erfolg"]


def test_16_gueltiges_formular_zeigt_den_dank(formular):
    gut = formular["act"]["gut"]
    assert gut["erfolg"] and not gut["formular"], f"Nach dem Absenden: {gut}"
    assert gut["text"] == "Danke, Erika Muster! Wir melden uns innerhalb eines Werktags.", gut["text"]
    assert "?" not in gut["adresse"], f"Die Seite wurde neu geladen: {gut['adresse']}"


def test_17_telefon_ohne_querscrollen(telefon):
    assert telefon["viewport"]["width"] == 390
    assert telefon["scroll_width"] <= 390, f"Die Seite ist am Telefon {telefon['scroll_width']} px breit."


def test_18_telefon_menue_auf_und_zu(telefon):
    a = telefon["act"]
    assert not a.get("fehlt"), "#menue-knopf fehlt."
    assert a["knopf"], "Der Menü-Knopf ist am Telefon nicht sichtbar."
    assert a["start"] == {"expanded": "false", "links": False, "keiner": True}, f"Beim Laden: {a['start']}"
    assert a["offen"] == {"expanded": "true", "links": True, "keiner": False}, f"Nach dem ersten Klick: {a['offen']}"
    assert a["zu"] == {"expanded": "false", "links": False, "keiner": True}, f"Nach dem zweiten Klick: {a['zu']}"


def test_19_telefon_menue_schliesst_nach_link(telefon):
    a = telefon["act"]
    assert a.get("offen", {}).get("links"), "Das Menü ließ sich gar nicht öffnen."
    assert a.get("nach_link") == {"expanded": "false", "links": False, "keiner": True}, f"Nach Klick auf einen Link: {a.get('nach_link')}"


def test_20_telefon_untereinander_und_grosse_knoepfe(telefon):
    a = telefon["act"]
    for name, lage in (("Karten", a["karten_lage"]), ("Tarife", a["tarife_lage"])):
        assert len(lage) == 2 and lage[0][1] < lage[1][1] and abs(lage[0][0] - lage[1][0]) <= 4, f"{name} stehen nicht untereinander: {lage}"
    for name, h in (("Menü-Knopf", a["knopf_hoehe"]), ("Vorführung anfragen", a["cta_hoehe"]), ("Anfrage senden", a["absenden_hoehe"])):
        assert h >= 40, f"{name} ist am Telefon nur {h} px hoch."
