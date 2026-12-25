#!/usr/bin/env python3
"""Descarga incremental de los sumarios diarios del BOE (API de datos abiertos) desde 2021-01-01.

Guarda, por día, solo las disposiciones de la sección II (A: nombramientos; B: oposiciones y concursos)
en CACHE/boe/sumarios/AAAA/AAAAMMDD.json. Los días sin BOE (404) se anotan en sin_boe.txt.
Uso: boe_sumarios.py CACHE [desde AAAA-MM-DD] [hilos]
"""
import json, sys, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import http
from privacidad import limpia_obj

CACHE = Path(sys.argv[1]) / "boe" / "sumarios"
DESDE = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2021, 1, 1)
HILOS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
API = "https://www.boe.es/datosabiertos/api/boe/sumario/{}"
CACHE.mkdir(parents=True, exist_ok=True)
SIN = CACHE / "sin_boe.txt"
sin_boe = set(SIN.read_text().split()) if SIN.exists() else set()


def lista(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def extraer(d):
    out = []
    for diario in lista(d["data"]["sumario"].get("diario")):
        num = diario.get("numero")
        for s in lista(diario.get("seccion")):
            if s.get("codigo") not in ("2A", "2B"):
                continue
            for dep in lista(s.get("departamento")):
                bloques = [(e.get("nombre", ""), lista(e.get("item"))) for e in lista(dep.get("epigrafe"))]
                bloques.append(("", lista(dep.get("item"))))
                for epi, items in bloques:
                    for it in items:
                        out.append({
                            "id": it.get("identificador"), "seccion": s["codigo"], "numero": num,
                            "dep_codigo": dep.get("codigo"), "departamento": dep.get("nombre"),
                            "epigrafe": epi, "titulo": it.get("titulo"),
                            "url_pdf": (it.get("url_pdf") or {}).get("texto") if isinstance(it.get("url_pdf"), dict) else it.get("url_pdf"),
                            "url_html": it.get("url_html"), "url_xml": it.get("url_xml"),
                        })
    return out


def bajar(dia):
    f = CACHE / str(dia.year) / f"{dia:%Y%m%d}.json"
    st, body = http(API.format(f"{dia:%Y%m%d}"), accept="application/json", timeout=90, pausa=0.3)
    if st == 404:
        return dia, "sin_boe"
    if st != 200 or not body:
        return dia, f"error {st}"
    try:
        items = extraer(json.loads(body))
    except Exception as e:
        return dia, f"error formato {e!r}"[:200]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(limpia_obj({"fecha": f"{dia:%Y-%m-%d}", "items": items}), ensure_ascii=False))
    return dia, "ok"


hoy = dt.date.today()
dias, d = [], DESDE
while d <= hoy:
    f = CACHE / str(d.year) / f"{d:%Y%m%d}.json"
    reciente = (hoy - d).days <= 2  # se vuelven a pedir los últimos días (pueden aparecer más tarde)
    if reciente or (not f.exists() and f"{d:%Y%m%d}" not in sin_boe):
        dias.append(d)
    d += dt.timedelta(days=1)
print(f"Sumarios por descargar: {len(dias)}", file=sys.stderr)
errores = []
with ThreadPoolExecutor(HILOS) as ex:
    for dia, res in ex.map(bajar, dias):
        if res == "sin_boe" and (hoy - dia).days > 2:
            sin_boe.add(f"{dia:%Y%m%d}")
        elif res.startswith("error"):
            errores.append(f"{dia} {res}")
SIN.write_text("\n".join(sorted(sin_boe)) + "\n")
print(f"Errores: {len(errores)}", *errores[:20], sep="\n", file=sys.stderr)
