#!/usr/bin/env python3
"""Recoge publicaciones de empleo público de boletines autonómicos y provinciales y las asigna a su entidad.

Salida: data/publicaciones/<boletin>-AAAA.csv, con las mismas columnas que boe-AAAA.csv.
Uso: boletines_publicaciones.py CACHE DATA [minutos_descarga] [fuente,fuente...]
"""
import importlib, sys, time, traceback, datetime as dt
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import escribir_csv, leer_csv
from emparejar import Emparejador
from clasificar import ACTOS, PROCESO, clasifica, CAMPOS
from boe_texto import analizar_texto

FUENTES = ["cido", "bocyl", "boa", "boja", "bocm", "doe", "docm", "bocan", "dog", "dogv", "boib", "bon", "bor", "bome",
           "bop_cordoba", "bop_badajoz", "bop_granada", "bop_coruna", "bog", "webs"]
CACHE, DATA = Path(sys.argv[1]), Path(sys.argv[2])
MINUTOS = float(sys.argv[3]) if len(sys.argv) > 3 else 30
ELEGIDAS = sys.argv[4].split(",") if len(sys.argv) > 4 and sys.argv[4] else FUENTES
DESDE = dt.date(2021, 1, 1)

mods = {f: importlib.import_module(f"boletines.{f}") for f in ELEGIDAS}
inicio = time.time()
for i, (nombre, m) in enumerate(mods.items()):
    resto = len(mods) - i
    fin = time.time() + max(60, (MINUTOS * 60 - (time.time() - inicio)) / resto)
    t0 = time.time()
    try:
        m.recoger(CACHE, DESDE, fin)
        print(f"{nombre}: descarga terminada en {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    except Exception:
        print(f"{nombre}: ERROR en la descarga\n{traceback.format_exc()[-800:]}", file=sys.stderr, flush=True)

emp = Emparejador(DATA)
for nombre, m in mods.items():
    por_anio, vistos = defaultdict(list), set()
    for it in m.items(CACHE):
        if not it.get("fecha") or it["fecha"] < str(DESDE) or it["id"] in vistos:
            continue
        vistos.add(it["id"])
        if it.get("entidad_uid") in emp.ent:  # la fuente ya sabe de qué entidad es (p. ej. su propia web)
            uid, how, org = it["entidad_uid"], "web_propia", it.get("departamento", "")
        elif m.BOLETIN == "cido":
            uid, how, org = emp.cido(it.get("departamento", ""), it["titulo"], m.CCAA)
        else:
            uid, how, org = emp.regional(it.get("departamento", ""), it["titulo"], m.CCAA, getattr(m, "PROVINCIA", None))
        det = it.get("analisis") or (analizar_texto(it["texto"]) if it.get("texto") else {})
        pl = det.get("plazas", [])
        fila = {k: it.get(k, "") for k in CAMPOS}
        fila.update({
            "boletin": m.BOLETIN, "seccion": it.get("seccion", ""),
            "tipo_acto": it.get("tipo_acto") or clasifica(ACTOS, it["titulo"]),
            "proceso": clasifica(PROCESO, f'{it["titulo"]} {it.get("epigrafe", "")}'),
            "entidad_uid": uid or "", "entidad_nombre": emp.ent[uid]["nombre"] if uid else "", "emparejado": how, "organo_texto": org,
            "n_plazas": it.get("n_plazas") or (sum(p["n"] for p in pl) if pl else ""),
            "plazas": it.get("plazas") or " | ".join(f'{p["n"]} {p["denominacion"]}' for p in pl[:10]),
            "sistema": it.get("sistema") or "|".join(det.get("sistema", [])),
            "turno": "|".join(det.get("turno", [])), "personal": it.get("personal") or "|".join(det.get("personal", [])),
            "grupos": it.get("grupos") or "|".join(det.get("grupos", [])),
            "estabilizacion": {True: "si", False: "no"}.get(det.get("estabilizacion"), ""), "plazo": det.get("plazo", ""),
            "boletines_citados": it.get("boletines_citados") or "|".join(f"{b}:{n}:{fe}" for b, n, fe in det.get("boletines", [])),
        })
        por_anio[it["fecha"][:4]].append(fila)
    for anio, filas in sorted(por_anio.items()):
        ruta = DATA / "publicaciones" / f"{m.BOLETIN}-{anio}.csv"
        # Lo ya publicado que esta caché no tiene (p. ej. cargado desde otro ordenador) se conserva
        previas = [r for r in leer_csv(ruta) if r["id"] not in vistos] if ruta.exists() else []
        filas += previas
        filas.sort(key=lambda r: (r["fecha"], r["id"]))
        escribir_csv(ruta, filas, CAMPOS)
        with open(DATA / "_escritos.txt", "a") as fh:
            fh.write(f"{ruta}\n")
        con = sum(1 for x in filas if x["entidad_uid"])
        print(f"{nombre} {anio}: {len(filas)} publicaciones, {con} con entidad, {len(previas)} conservadas de la versión publicada", file=sys.stderr)
