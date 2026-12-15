"""Browser-Sonde: lädt eine Seite in Chrome ohne Fenster und berichtet, was nur ein Browser sieht.

Ein Shader ist für Python und für jede Syntaxprüfung nur ein String. Ob er übersetzt, ob die Fläche etwas zeigt
und ob sich das Bild bewegt, entscheidet sich erst im Browser. Die Sonde liefert die Seite über einen lokalen
Server aus, hängt ein Messskript davor und bekommt dessen Bericht als JSON zurück. Nur Standardbibliothek und
ein installiertes Chrome; kein Sandboxing hier, der Aufrufer läuft schon unter sandbox-exec.

    python browser_probe.py <ordner> [--page index.html] [--width 1280] [--height 800] [--select "a.cta"]
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

CHROME = [os.environ.get("CHROME_BIN", ""), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          "/Applications/Chromium.app/Contents/MacOS/Chromium", "/usr/bin/google-chrome", "/usr/bin/chromium"]
REPORT, FRAME = "/__sonde", "/__sonde.html"

# Läuft vor allen Skripten der Seite. Sammelt Fehler, zwingt WebGL, das gezeichnete Bild zu behalten (sonst ist
# die Fläche außerhalb des Zeichenvorgangs leer), und misst nach dem Laden zweimal im Abstand von __WAIT__ ms.
MEASURE = r"""
(() => {
  const errors = [], warnings = [];
  const text = (args) => args.map((a) => (a && a.stack) || String(a)).join(' ').slice(0, 2000);
  for (const [name, list] of [['error', errors], ['warn', warnings]]) {
    const orig = console[name].bind(console);
    console[name] = (...args) => { list.push(text(args)); orig(...args); };
  }
  addEventListener('error', (e) => {
    const t = e.target;
    if (t && t !== window && (t.src || t.href)) errors.push('Laden fehlgeschlagen: ' + (t.src || t.href));
    else errors.push((e.message || 'Fehler') + (e.filename ? ' (' + e.filename.split('/').pop() + ':' + e.lineno + ')' : ''));
  }, true);
  addEventListener('unhandledrejection', (e) => errors.push('Promise abgelehnt: ' + text([e.reason])));
  const getContext = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, attrs) {
    return getContext.call(this, type, /webgl/.test(type) ? { ...attrs, preserveDrawingBuffer: true } : attrs);
  };

  const N = 32;
  function pixels(canvas) {
    try {
      const c = document.createElement('canvas');
      c.width = c.height = N;
      const g = c.getContext('2d', { willReadFrequently: true });
      g.drawImage(canvas, 0, 0, N, N);
      return g.getImageData(0, 0, N, N).data;
    } catch (e) { return null; }
  }
  function box(el) {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    const shown = r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden' && +s.opacity > 0;
    return { x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height), shown };
  }
  function name(el) {
    return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList.length ? '.' + [...el.classList].join('.') : '');
  }
  function selected(sel) {
    const el = document.querySelector(sel);
    if (!el) return { selector: sel, found: false };
    el.scrollIntoView({ block: 'center', behavior: 'instant' });
    const b = box(el), top = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2);
    const free = !!top && (top === el || el.contains(top));
    return { selector: sel, found: true, ...b, text: (el.innerText || '').trim().slice(0, 200),
             covered_by: b.shown && !free && top ? name(top) : null };
  }
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  async function measure() {
    await wait(__SETTLE__);
    const canvases = [...document.querySelectorAll('canvas')];
    const first = canvases.map(pixels);
    await wait(__WAIT__);
    const report = { errors, warnings, title: document.title,
      viewport: { width: innerWidth, height: innerHeight },
      scroll_width: document.documentElement.scrollWidth,
      canvases: canvases.map((canvas, i) => {
        const a = first[i], b = pixels(canvas), out = { ...box(canvas), buffer: [canvas.width, canvas.height] };
        if (!a || !b) return { ...out, readable: false };
        const colors = new Set();
        let moved = 0;
        for (let p = 0; p < b.length; p += 4) {
          colors.add((b[p] >> 3) + ',' + (b[p + 1] >> 3) + ',' + (b[p + 2] >> 3) + ',' + (b[p + 3] >> 3));
          if (Math.abs(a[p] - b[p]) + Math.abs(a[p + 1] - b[p + 1]) + Math.abs(a[p + 2] - b[p + 2]) > 6) moved++;
        }
        // colors: verschiedene Farben im 32x32-Abbild (1 = einfarbig); moved: Anteil der Punkte, die sich geändert haben
        return { ...out, readable: true, colors: colors.size, moved: +(moved / (N * N)).toFixed(3) };
      }),
      selected: __SELECT__.map(selected) };
    // Eigenes Skript der Abnahme (act): darf klicken und tippen, sein Rückgabewert steht im Bericht unter act.
    try { report.act = await (async () => { __ACT__ })(); } catch (e) { report.act_error = String((e && e.stack) || e); }
    await fetch('__REPORT__', { method: 'POST', body: JSON.stringify(report) });
  }
  if (document.readyState === 'complete') measure(); else addEventListener('load', measure);
})();
"""


class ProbeError(RuntimeError):
    """Die Sonde selbst kam nicht zu einem Bericht (kein Chrome, kein WebGL, Zeit abgelaufen)."""


def chrome_binary() -> str:
    for candidate in CHROME:
        if candidate and Path(candidate).is_file():
            return candidate
    raise ProbeError("Kein Chrome gefunden. Installiere Google Chrome oder setze CHROME_BIN.")


def probe(folder: Path | str, page: str = "index.html", width: int = 1280, height: int = 800,
          select: tuple[str, ...] = (), settle_ms: int = 700, wait_ms: int = 1000, timeout: float = 30,
          act: str = "") -> dict[str, Any]:
    """Lädt folder/page in Chrome und gibt den Bericht des Messskripts zurück.

    errors/warnings: Konsole, Skriptfehler, nicht geladene Dateien. canvases: Größe, Farbenzahl und Bewegung je
    Canvas. selected: je CSS-Selektor, ob das Element da, sichtbar und nicht verdeckt ist.
    act: JavaScript (Rumpf einer async-Funktion), das nach dem Messen in der Seite läuft; es kann `wait(ms)`,
    `box(el)` und `selected(sel)` nutzen. Sein Rückgabewert steht im Bericht unter `act`, ein Fehler unter `act_error`.
    """
    folder = Path(folder).resolve()
    if not (folder / page).is_file():
        raise ProbeError(f"{page} fehlt.")
    script = (MEASURE.replace("__SETTLE__", str(settle_ms)).replace("__WAIT__", str(wait_ms))
              .replace("__SELECT__", json.dumps(list(select))).replace("__REPORT__", REPORT).replace("__ACT__", act))
    # Die Seite läuft in einem Rahmen mit genau der gewünschten Größe: Ein Chrome-Fenster wird nie schmaler als
    # 500 px, und seine Höhe schließt die Fensterleiste ein. Im Rahmen stimmen Breite, Höhe und Media Queries.
    frame = (f'<!doctype html><title>Sonde</title><body style="margin:0"><iframe src="/{page}" '
             f'style="border:0;display:block;width:{width}px;height:{height}px"></iframe>')
    report: dict[str, Any] = {}
    done = threading.Event()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self) -> None:
            target = folder / self.path.split("?")[0].lstrip("/")
            if self.path == FRAME:
                body = frame.encode()
            elif target.suffix == ".html" and target.is_file():
                body = f"<!doctype html><script>{script}</script>".encode() + target.read_bytes()
            else:
                return super().do_GET()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if self.path == REPORT:
                report.update(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
                done.set()
            self.send_response(204)
            self.end_headers()

        def log_message(self, *args: Any) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    profile = tempfile.mkdtemp(prefix="sonde-")  # außerhalb des Laufordners, damit Chrome dort nichts hinterlässt
    # --use-mock-keychain: Ohne den echten Benutzerordner wartet Chrome sonst endlos auf den macOS-Schlüsselbund.
    argv = [chrome_binary(), "--headless=new", "--no-sandbox", "--use-mock-keychain", f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--mute-audio",
            f"--window-size={max(width, 500)},{height + 200}", f"http://127.0.0.1:{server.server_port}{FRAME}"]
    proc = subprocess.Popen(argv, env={**os.environ, "HOME": profile}, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        if not done.wait(timeout):
            raise ProbeError(f"Kein Bericht nach {timeout:.0f}s: Die Seite hat nicht fertig geladen oder Chrome startet nicht.")
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        server.shutdown()
        server.server_close()
        shutil.rmtree(profile, ignore_errors=True)
    return report


def main() -> None:
    p = argparse.ArgumentParser(description="Browser-Sonde: lädt eine Seite in Chrome ohne Fenster.")
    p.add_argument("folder")
    p.add_argument("--page", default="index.html")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=800)
    p.add_argument("--select", action="append", default=[], help="CSS-Selektor, mehrfach möglich")
    a = p.parse_args()
    try:
        print(json.dumps(probe(a.folder, a.page, a.width, a.height, tuple(a.select)), indent=1, ensure_ascii=False))
    except ProbeError as exc:
        sys.exit(f"FEHLER: {exc}")


if __name__ == "__main__":
    main()
