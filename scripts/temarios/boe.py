#!/usr/bin/env python3
"""Descarga el texto (XML) del BOE de las convocatorias que traen el temario en el propio BOE y extrae sus temas.

Toma la lista de data/documentos/documentos.csv.gz (tipo temario, confianza texto_boe) y guarda una línea por
convocatoria en CACHE/temas.jsonl. Incremental: solo lee lo que falta o lo extraído con una versión anterior.
Uso: boe.py CACHE DATA [minutos] [hilos]
"""
import csv, gzip, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import http
from privacidad import limpia_obj
from temarios.temas import extraer

VERSION = 1
CACHE = Path(sys.argv[1]); CACHE.mkdir(parents=True, exist_ok=True)
DATA = Path(sys.argv[2])
MINUTOS = float(sys.argv[3]) if len(sys.argv) > 3 else 30
HILOS = int(sys.argv[4]) if len(sys.argv) > 4 else 6
FICH = CACHE / "temas.jsonl"

ids = {}
with gzip.open(DATA / "documentos" / "documentos.csv.gz", "rt", encoding="utf-8", newline="") as fh:
    for r in csv.DictReader(fh):
        if r["tipo"] == "temario" and r["confianza"] == "texto_boe":
            ids[r["convocatoria"]] = 1
ids = list(ids)
hechos = {}
if FICH.exists():
    for linea in FICH.open(encoding="utf-8"):
        try:
            r = json.loads(linea)
            if r.get("version") == VERSION:
                hechos[r["id"]] = r
        except Exception:
            pass
pend = sorted((i for i in ids if i not in hechos), reverse=True)
print(f"Temarios: {len(ids)} convocatorias con temario en el BOE; {len(hechos)} ya leídas; {len(pend)} pendientes", file=sys.stderr)
fin = time.time() + MINUTOS * 60


def uno(i):
    if time.time() > fin:
        return None
    st, body = http(f"https://www.boe.es/diario_boe/xml.php?id={i}", timeout=60, pausa=0.2)
    if st != 200 or not body:
        return None
    try:
        return {"id": i, "version": VERSION, "temas": extraer(body)}
    except Exception as e:
        return {"id": i, "version": VERSION, "temas": [], "error": repr(e)[:100]}


n = 0
with ThreadPoolExecutor(HILOS) as ex:
    for r in ex.map(uno, pend):
        if r:
            hechos[r["id"]] = r
            n += 1
with FICH.open("w", encoding="utf-8") as fh:
    for r in hechos.values():
        fh.write(json.dumps(limpia_obj(r), ensure_ascii=False) + "\n")
con = sum(1 for r in hechos.values() if r["temas"])
print(f"Temarios: {n} leídas ahora; {con} con temas extraídos; {sum(len(r['temas']) for r in hechos.values())} temas", file=sys.stderr)
