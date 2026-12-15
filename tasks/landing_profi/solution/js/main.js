// Menü am Telefon
const knopf = document.getElementById('menue-knopf');
const menue = document.getElementById('hauptmenue');
function menueZeigen(offen) {
  menue.classList.toggle('offen', offen);
  knopf.setAttribute('aria-expanded', String(offen));
}
knopf.addEventListener('click', () => menueZeigen(knopf.getAttribute('aria-expanded') !== 'true'));
menue.addEventListener('click', (e) => { if (e.target.closest('a')) menueZeigen(false); });

// Preise monatlich oder jährlich
const PREISE = { start: 9, team: 19, betrieb: 49 };
const jaehrlich = document.getElementById('abrechnung-jaehrlich');
function preiseZeigen() {
  for (const tarif of document.querySelectorAll('.tarif')) {
    const monat = PREISE[tarif.dataset.tarif];
    tarif.querySelector('.preis').textContent = jaehrlich.checked ? `${monat * 10} € pro Jahr` : `${monat} € pro Monat`;
  }
}
jaehrlich.addEventListener('change', preiseZeigen);
preiseZeigen();

// Kontaktformular
const formular = document.getElementById('kontaktformular');
const erfolg = document.getElementById('formular-erfolg');
const REGELN = {
  name: (f) => (f.value.trim() ? '' : 'Bitte nennen Sie Ihren Namen.'),
  email: (f) => (/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(f.value.trim()) ? '' : 'Bitte geben Sie eine gültige E-Mail-Adresse an.'),
  nachricht: (f) => (f.value.trim().length >= 20 ? '' : 'Bitte schreiben Sie mindestens 20 Zeichen.'),
  datenschutz: (f) => (f.checked ? '' : 'Bitte stimmen Sie der Verarbeitung zu.'),
};
formular.addEventListener('submit', (e) => {
  e.preventDefault();
  let gueltig = true;
  for (const [id, regel] of Object.entries(REGELN)) {
    const feld = document.getElementById(id);
    const meldung = regel(feld);
    document.getElementById(`fehler-${id}`).textContent = meldung;
    if (meldung) { feld.setAttribute('aria-invalid', 'true'); gueltig = false; } else feld.removeAttribute('aria-invalid');
  }
  if (!gueltig) return;
  erfolg.textContent = `Danke, ${document.getElementById('name').value.trim()}! Wir melden uns innerhalb eines Werktags.`;
  formular.hidden = true;
  erfolg.hidden = false;
});
