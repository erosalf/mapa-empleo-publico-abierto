#!/usr/bin/env python3
"""Descarga incremental del XML del BOE de cada convocatoria (y de sus actos posteriores) y extrae sus documentos.

Guarda un registro por disposición en CACHE/boe/AAAA.jsonl (CACHE = caché de la rama cache-docs).
- Primero lo que nunca se ha analizado (de lo más reciente a lo más antiguo).
- Después vuelve a leer las convocatorias de los últimos 24 meses analizadas hace más de 30 días, porque el BOE va
  añadiendo a cada convocatoria sus disposiciones posteriores (admitidos, tribunal, aprobados...).
Se detiene al agotar el presupuesto de minutos.
Uso: boe.py CACHE DATA [minutos] [hilos]
"""
import csv, datetime as dt, glob, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import http
from privacidad import limpia_obj
from documentos.texto import analizar, VERSION

CACHE = Path(sys.argv[1]) / "boe"; CACHE.mkdir(parents=True, exist_ok=True)
DATA = Path(sys.argv[2])
MINUTOS = float(sys.argv[3]) if len(sys.argv) > 3 else 40
HILOS = int(sys.argv[4]) if len(sys.argv) > 4 else 4
HOY = dt.date.today()

INTERESA = {("convocatoria", "ingreso"), ("convocatoria", "docente_universitario"), ("convocatoria", "otro"),
            ("admitidos", "ingreso"), ("tribunal", "ingreso"), ("resultado", "ingreso"), ("correccion", "ingreso"),
            ("admitidos", "docente_universitario"), ("resultado", "docente_universitario"), ("otro", "ingreso")}

# Lo ya analizado: id -> fecha de análisis
hechos = {}
for f in CACHE.glob("*.jsonl"):
    for linea in f.open(encoding="utf-8"):
        try:
            r = json.loads(linea)
            if r.get("version", 1) < VERSION:
                continue  # analizado con una versión anterior del extractor: se vuelve a leer
            hechos[r["id"]] = max(hechos.get(r["id"], ""), r.get("analizado", ""))
        except Exception:
            pass

pubs = []
for f in sorted(glob.glob(str(DATA / "publicaciones" / "boe-*.csv"))):
    with open(f, newline="", encoding="utf-8") as fh:
        pubs += [r for r in csv.DictReader(fh) if (r["tipo_acto"], r["proceso"]) in INTERESA]
pubs.sort(key=lambda r: r["fecha"], reverse=True)

nuevos = [r for r in pubs if r["id"] not in hechos]
limite = (HOY - dt.timedelta(days=730)).isoformat()
viejo = (HOY - dt.timedelta(days=30)).isoformat()
refrescar = [r for r in pubs if r["id"] in hechos and r["tipo_acto"] == "convocatoria" and r["fecha"] >= limite and hechos[r["id"]] < viejo]
pend = nuevos + refrescar
print(f"Documentos BOE: {len(hechos)} analizadas, {len(nuevos)} nuevas, {len(refrescar)} para refrescar", file=sys.stderr)
fin = time.time() + MINUTOS * 60


def uno(r):
    if time.time() > fin:
        return None
    st, body = http(f"https://www.boe.es/diario_boe/xml.php?id={r['id']}", timeout=60, pausa=0.2)
    if st != 200 or not body:
        return {"id": r["id"], "error": st}
    try:
        d = analizar(body)
    except Exception as e:
        return {"id": r["id"], "error": repr(e)[:100]}
    d["id"] = r["id"]
    d["analizado"] = HOY.isoformat()
    return d


salidas, n, err = {}, 0, 0
try:
    with ThreadPoolExecutor(HILOS) as ex:
        for d in ex.map(uno, pend):
            if d is None:
                continue
            if "error" in d:
                err += 1
                continue
            anio = d["id"].split("-")[2]
            if anio not in salidas:
                salidas[anio] = (CACHE / f"{anio}.jsonl").open("a", encoding="utf-8")
            salidas[anio].write(json.dumps(limpia_obj(d), ensure_ascii=False) + "\n")
            n += 1
finally:
    for f in salidas.values():
        f.close()

# Compactar: una línea por id (la más reciente)
for f in CACHE.glob("*.jsonl"):
    ult = {}
    for linea in f.open(encoding="utf-8"):
        try:
            r = json.loads(linea)
        except Exception:
            continue
        if r["id"] not in ult or r.get("analizado", "") >= ult[r["id"]].get("analizado", ""):
            ult[r["id"]] = r
    with f.open("w", encoding="utf-8") as fh:
        for r in sorted(ult.values(), key=lambda x: x["id"]):
            fh.write(json.dumps(limpia_obj(r), ensure_ascii=False) + "\n")
print(f"Documentos BOE: {n} analizadas ahora, {err} errores, {max(0, len(pend) - n - err)} quedan para otra ejecución", file=sys.stderr)
