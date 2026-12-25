#!/usr/bin/env python3
"""Exporta bases, temario, solicitud y temas de las convocatorias publicadas desde DESDE, para buscaopo.es.

Una línea JSON por convocatoria, identificada por la URL de su anuncio sin «https://» ni «www.» (la misma que
field_enlace_oficial de los nodos «publicacion» de buscaopo.es):
  {"url", "id", "bases": [[título, url]], "temario": [[título, url]], "solicitud": [[título, url]],
   "web": [[título, url]], "n_temas": n, "temas": "1. ...\n2. ..."}
Solo enlaces oficiales; «probable» y «pendiente» no se exportan.
Uso: documentos.py DATA DESDE(AAAA-MM-DD) SALIDA.jsonl
"""
import csv, glob, gzip, json, re, sys
from collections import defaultdict
from pathlib import Path

DATA, DESDE, SALIDA = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
FUERA = {"probable", "pendiente_analizar", "mismo_cuerpo"}
ORDEN = ["texto_boe", "texto_boletin", "anuncio_enlazado", "enlace_oficial", "boletin_citado", "extracto_boe", "extracto_boletin"]


def corta(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").rstrip("/")


def main():
    pubs = {}
    for f in sorted(glob.glob(str(DATA / "publicaciones" / "*.csv"))):
        if f[-8:-4] < DESDE[:4]:
            continue
        with open(f, newline="", encoding="utf-8") as fh:
            for p in csv.DictReader(fh):
                if p["fecha"] >= DESDE and p["tipo_acto"] == "convocatoria" and p["proceso"] != "provision_puestos":
                    pubs[p["id"]] = p
    docs = defaultdict(lambda: defaultdict(list))
    with gzip.open(DATA / "documentos" / "documentos.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["convocatoria"] in pubs and r["confianza"] not in FUERA and r["tipo"] in ("bases", "temario", "solicitud", "web"):
                docs[r["convocatoria"]][r["tipo"]].append(r)
    temas = defaultdict(list)
    with gzip.open(DATA / "temarios" / "temas.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            c = r["temario"].split("#")[0]
            if c in pubs:
                temas[c].append(r)
    n = 0
    with open(SALIDA, "w", encoding="utf-8") as out:
        for i, p in pubs.items():
            d = docs.get(i, {})
            ts = temas.get(i, [])
            if (not d and not ts) or not corta(p["url_html"] or p["url_pdf"]):
                continue
            fila = {"url": corta(p["url_html"] or p["url_pdf"]), "id": i}
            for t in ("bases", "temario", "solicitud", "web"):
                xs = sorted(d.get(t, []), key=lambda r: ORDEN.index(r["confianza"]) if r["confianza"] in ORDEN else 99)
                vistos, lista = set(), []
                for r in xs:
                    if r["url"] not in vistos:
                        vistos.add(r["url"]); lista.append([r["titulo"][:250], r["url"][:2000]])
                fila[t] = lista[:6]
            bloque, lineas = None, []
            for t in ts:
                if t["bloque"] and t["bloque"] != bloque:
                    bloque = t["bloque"]; lineas.append(f"\n{bloque}")
                lineas.append(f"{t['n']}. {t['texto']}")
            fila["n_temas"] = len(ts)
            fila["temas"] = "\n".join(lineas).strip()[:60000]
            out.write(json.dumps(fila, ensure_ascii=False) + "\n")
            n += 1
    print(f"{SALIDA}: {n} convocatorias desde {DESDE} con documentos o temas (de {len(pubs)})", file=sys.stderr)


if __name__ == "__main__":
    main()
