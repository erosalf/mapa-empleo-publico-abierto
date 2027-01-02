#!/usr/bin/env python3
"""Descarga incremental del texto (XML) de cada disposición de la sección II.B y extrae sus datos.

Lee los sumarios de CACHE/boe/sumarios y añade a CACHE/boe/detalle/AAAA.jsonl un registro por disposición.
Se detiene al agotar el presupuesto de minutos, para repartir la carga inicial (~5 años) entre ejecuciones.
Uso: boe_detalle.py CACHE [minutos] [hilos]
"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import http
from privacidad import limpia_obj
from boe_texto import analizar

VERSION = 2          # 2: plazas con números compuestos en letra («sesenta y siete»). Lo analizado antes se repite, tras lo pendiente
REVISAR_DESDE = 2026  # solo de este año en adelante

CACHE = Path(sys.argv[1]) / "boe"
MINUTOS = float(sys.argv[2]) if len(sys.argv) > 2 else 30
HILOS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
DET = CACHE / "detalle"; DET.mkdir(parents=True, exist_ok=True)

hechos, viejos = set(), set()
for f in DET.glob("*.jsonl"):
    for linea in f.open(encoding="utf-8"):
        try:
            r = json.loads(linea)
            hechos.add(r["id"])
            (viejos.add if r.get("v", 1) < VERSION and int(r["id"].split("-")[2]) >= REVISAR_DESDE else viejos.discard)(r["id"])
        except Exception:
            pass
pend, repaso = [], []
for f in sorted((CACHE / "sumarios").glob("*/*.json"), reverse=True):  # primero lo más reciente
    for it in json.loads(f.read_text())["items"]:
        if it["seccion"] == "2B" and it["id"] not in hechos and it.get("url_xml"):
            pend.append(it)
        elif it["id"] in viejos and it.get("url_xml"):
            repaso.append(it)
print(f"Detalle: {len(hechos)} hechos, {len(pend)} pendientes, {len(repaso)} por repasar", file=sys.stderr)
pend += repaso
fin = time.time() + MINUTOS * 60


def uno(it):
    if time.time() > fin:
        return None
    st, body = http(it["url_xml"], timeout=60, pausa=0.25)
    if st != 200 or not body:
        return {"id": it["id"], "error": st}
    try:
        r = analizar(body)
    except Exception as e:
        return {"id": it["id"], "error": repr(e)[:100]}
    r["id"], r["v"] = it["id"], VERSION
    return r


salidas, n, err = {}, 0, 0
try:
    with ThreadPoolExecutor(HILOS) as ex:
        for r in ex.map(uno, pend):
            if r is None:
                continue
            if "error" in r:
                err += 1
                continue  # se reintenta en la próxima ejecución
            anio = r["id"].split("-")[2]
            if anio not in salidas:
                salidas[anio] = (DET / f"{anio}.jsonl").open("a", encoding="utf-8")
            salidas[anio].write(json.dumps(limpia_obj(r), ensure_ascii=False) + "\n")
            n += 1
finally:
    for f in salidas.values():
        f.close()
print(f"Detalle: {n} nuevos, {err} errores, {max(0, len(pend) - n - err)} quedan para otra ejecución", file=sys.stderr)
