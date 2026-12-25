#!/usr/bin/env python3
"""Genera los datos de la vista «Temarios» de la web a partir de data/temarios/.

- web/datos/temarios.json: lista de temarios, sus afines y los grupos (se carga al abrir la vista).
- web/datos/temas/NNN.json: temas de cada temario, en trozos de TROZO temarios (se cargan al abrir uno).
Uso: web.py  (después de scripts/web_datos.py)
"""
import csv, gzip, json, os, sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
DATA = RAIZ / "data" / "temarios"
OUT = RAIZ / "web" / "datos"
TROZO = 50
ETIQUETAS = {
    "constitucion": "Constitución", "union_europea": "Unión Europea", "organizacion_territorial": "Organización territorial y CCAA",
    "gobierno_y_age": "Gobierno y Administración del Estado", "procedimiento_administrativo": "Procedimiento administrativo (Ley 39/2015)",
    "regimen_juridico_sector_publico": "Régimen jurídico del sector público (Ley 40/2015)", "fuentes_del_derecho": "Fuentes del Derecho",
    "jurisdiccion_contenciosa": "Jurisdicción contencioso-administrativa", "empleo_publico": "Empleo público (TREBEP)",
    "igualdad": "Igualdad y violencia de género", "discapacidad": "Discapacidad y dependencia", "transparencia": "Transparencia y buen gobierno",
    "proteccion_de_datos": "Protección de datos", "contratacion": "Contratación pública", "presupuestos_hacienda": "Presupuestos y Hacienda",
    "subvenciones": "Subvenciones", "patrimonio": "Patrimonio público", "regimen_local": "Régimen local",
    "administracion_electronica": "Administración electrónica", "prevencion_riesgos": "Prevención de riesgos laborales",
    "seguridad_social": "Seguridad Social", "atencion_ciudadania": "Atención a la ciudadanía", "ofimatica": "Ofimática",
    "informatica": "Informática y sistemas", "universidad": "Universidad", "sanidad": "Sanidad", "educacion": "Educación",
    "seguridad_policia": "Seguridad, policía y derecho penal", "medio_ambiente": "Medio ambiente", "urbanismo": "Urbanismo y territorio",
    "derecho_civil_mercantil": "Derecho civil y mercantil", "economia": "Economía", "gestion_publica": "Gestión pública",
    "especifica": "Temas específicos del puesto", "": "Temas específicos del puesto",
}


def leer(nombre):
    with open(DATA / nombre, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    ts = leer("temarios.csv")
    idx = {t["temario"]: i for i, t in enumerate(ts)}
    mats = list(ETIQUETAS)
    lista = []
    for t in ts:
        m = [[mats.index(x.split(":")[0]) if x.split(":")[0] in mats else mats.index("especifica"), int(x.split(":")[1])]
             for x in t["materias"].split("|") if x]
        lista.append([t["temario"], t["fecha"], t["entidad"], t["ambito"], t["puesto"], t["especialidad"], int(t["n_temas"]),
                      int(t["n_temas_distintos"]), int(t["grupo"]) if t["grupo"] else 0, m, t["url"],
                      t.get("puesto_catalogo", ""), t.get("puesto_generico", "")])
    af = defaultdict(list)
    for r in leer("afinidad.csv"):
        a, b = idx.get(r["temario_a"]), idx.get(r["temario_b"])
        if a is None or b is None:
            continue
        n, pa, pb = int(r["temas_comunes"]), float(r["parte_de_a"]), float(r["parte_de_b"])
        af[a].append([b, n, pa, pb])
        af[b].append([a, n, pb, pa])
    af = {k: sorted(v, key=lambda x: -x[2])[:25] for k, v in af.items()}
    grupos = [[int(g["grupo"]), int(g["temarios"]), int(g["entidades"]), g["puesto_mas_frecuente"], int(g["temas_comunes_a_todos"])] for g in leer("grupos.csv")]
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "temarios.json", "w", encoding="utf-8") as f:
        json.dump({"materias": [ETIQUETAS[m] for m in mats], "trozo": TROZO, "t": lista, "af": af, "grupos": grupos,
                   "materias_uso": [dict(m, etiqueta=ETIQUETAS.get(m["materia"], m["materia"])) for m in leer("materias.csv")]}, f, ensure_ascii=False, separators=(",", ":"))
    # temas por temario
    temas = defaultdict(list)
    with gzip.open(DATA / "temas.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["temario"] in idx:
                temas[idx[r["temario"]]].append(r)
    (OUT / "temas").mkdir(exist_ok=True)
    for k in range(0, len(ts), TROZO):
        trozo = []
        for i in range(k, min(k + TROZO, len(ts))):
            bl = list(dict.fromkeys(r["bloque"] for r in temas[i]))
            trozo.append({"b": bl, "t": [[bl.index(r["bloque"]), int(r["n"]), r["texto"], mats.index(r["materia"]) if r["materia"] in mats else 0, r["clave"]] for r in temas[i]]})
        with open(OUT / "temas" / f"{k // TROZO:03d}.json", "w", encoding="utf-8") as f:
            json.dump(trozo, f, ensure_ascii=False, separators=(",", ":"))
    print(f"web/datos/temarios.json: {len(ts)} temarios, {os.path.getsize(OUT / 'temarios.json') / 1e6:.1f} MB", file=sys.stderr)


if __name__ == "__main__":
    main()
