#!/usr/bin/env python3
"""Genera data/publicaciones/boe-AAAA.csv (sección II.B del BOE) con la entidad emisora y los datos del texto.

Uso: boe_publicaciones.py CACHE DATA
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import escribir_csv
from emparejar import Emparejador
from clasificar import ACTOS, PROCESO, clasifica, CAMPOS

CACHE, DATA = Path(sys.argv[1]) / "boe", Path(sys.argv[2])

detalle = {}
for f in (CACHE / "detalle").glob("*.jsonl"):
    for linea in f.open(encoding="utf-8"):
        try:
            r = json.loads(linea)
            detalle[r["id"]] = r
        except Exception:
            pass

MALAS = ("trabajo", "la presente", "las especialidades", "titularidad", "nuevo ingreso en")


def plazas_validas(det):
    """Filtra falsos positivos de plazas (detalles analizados con versiones anteriores del extractor)."""
    out, vistos = [], set()
    for p in det.get("plazas", []):
        d = p["denominacion"]
        if p["n"] > 3000 or d.startswith(MALAS) or (p["n"], d[:40]) in vistos:
            continue
        vistos.add((p["n"], d[:40]))
        out.append(p)
    return out


emp = Emparejador(DATA)
por_anio = defaultdict(list)
for f in sorted((CACHE / "sumarios").glob("*/*.json")):
    d = json.loads(f.read_text())
    for it in d["items"]:
        if it["seccion"] != "2B":
            continue
        uid, how, org = emp(it)
        det = detalle.get(it["id"], {})
        pl = plazas_validas(det)
        fila = {
            **{k: it.get(k, "") for k in ("id", "seccion", "departamento", "epigrafe", "titulo", "url_html", "url_pdf")},
            "fecha": d["fecha"], "boletin": "boe",
            "tipo_acto": clasifica(ACTOS, it["titulo"]), "proceso": clasifica(PROCESO, f'{it["titulo"]} {it["epigrafe"]}'),
            "entidad_uid": uid or "", "entidad_nombre": emp.ent[uid]["nombre"] if uid else "", "emparejado": how, "organo_texto": org,
            "n_plazas": sum(p["n"] for p in pl) or "",
            "plazas": " | ".join(f'{p["n"]} {p["denominacion"]}' for p in pl[:10]),
            "sistema": "|".join(det.get("sistema", [])), "turno": "|".join(det.get("turno", [])),
            "personal": "|".join(det.get("personal", [])), "grupos": "|".join(det.get("grupos", [])),
            "estabilizacion": {True: "si", False: "no"}.get(det.get("estabilizacion"), ""), "plazo": det.get("plazo", ""),
            "boletines_citados": "|".join(f"{b}:{n}:{fe}" for b, n, fe in det.get("boletines", [])),
        }
        por_anio[d["fecha"][:4]].append(fila)

total = 0
for anio, filas in sorted(por_anio.items()):
    escribir_csv(DATA / "publicaciones" / f"boe-{anio}.csv", filas, CAMPOS)
    total += len(filas)
    con = sum(1 for x in filas if x["entidad_uid"])
    print(f"{anio}: {len(filas)} disposiciones II.B, {con} con entidad, {sum(1 for x in filas if x['id'] in detalle)} con texto analizado", file=sys.stderr)
print(f"Total: {total}", file=sys.stderr)
