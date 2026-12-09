"""Verbrauch und Kosten je Lauf aus transcript.json (Usage je Antwort von pydantic-ai). Aufruf: python costs.py <label> haiku|sonnet"""
import json, sys
from pathlib import Path
PRICES = {  # USD je 1 Mio. Tokens: ungecachte Eingabe, Cache-Schreiben (5 min), Cache-Lesen, Ausgabe
    "haiku": (0.10, 0.125, 0.01, 0.50),   # bis 100k Tokens je Anfrage; darüber das Fünffache
    "sonnet": (2.00, 2.50, 0.10, 10.00),
}
def run_costs(folder: Path, kind: str):
    t = json.loads((folder / "transcript.json").read_text())
    tot = dict(inp=0, cw=0, cr=0, out=0, usd=0.0, lib=0.0, req=0, big=0)
    for m in t:
        u = m.get("usage") if m.get("kind") == "response" else None
        if not u:
            continue
        d = u.get("details", {})
        inp, cw, cr, out = d.get("input_tokens", 0), d.get("cache_creation_input_tokens", 0), d.get("cache_read_input_tokens", 0), u["output_tokens"]
        p = PRICES[kind]; f = 5 if kind == "haiku" and inp + cw + cr > 100_000 else 1
        tot["big"] += f == 5
        tot["usd"] += f * (inp * p[0] + cw * p[1] + cr * p[2] + out * p[3]) / 1e6
        tot["lib"] += float(u.get("cost") or 0)
        for k, v in (("inp", inp), ("cw", cw), ("cr", cr), ("out", out)):
            tot[k] += v
        tot["req"] += 1
    return tot
label, kind = sys.argv[1], sys.argv[2]
rows = []
for f in sorted(Path("runs", label).glob("*-*/")):
    if f.name.startswith("_") or not (f / "transcript.json").exists():
        continue
    c = run_costs(f, kind); rows.append(c)
    print(f"{f.name:18} Anfr {c['req']:3} ungecacht {c['inp']:7} Cache-schreiben {c['cw']:7} Cache-lesen {c['cr']:8} Ausgabe {c['out']:6} | USD {c['usd']:.4f} (pydantic-ai {c['lib']:.4f}) >100k: {c['big']}")
n = len(rows); s = {k: sum(r[k] for r in rows) for k in rows[0]}
print(f"SUMME {n} Läufe: Tokens {s['inp']+s['cw']+s['cr']+s['out']}, davon Cache-lesen {s['cr']/(s['inp']+s['cw']+s['cr']):.0%} der Eingabe, USD {s['usd']:.4f}, je Lauf {s['usd']/n:.4f} (pydantic-ai {s['lib']:.4f})")
