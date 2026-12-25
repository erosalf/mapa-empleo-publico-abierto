#!/usr/bin/env python3
"""Genera web/datos/documentos.json (documentos de cada convocatoria, compacto) a partir de data/documentos/.

Formato: {"tipos", "confianza", "cobertura", "urls", "titulos", "conv": {"AAAA-NNNN" o URL del anuncio sin https://www.: [[tipo, título, url, confianza, año], ...]}}
con tipo, título, url y confianza como índices de sus tablas; url -1 = el PDF del BOE de la propia convocatoria.
Uso: web.py  (después de scripts/web_datos.py)
"""
import csv, glob, gzip, json, os, re, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
DATA = RAIZ / "data" / "documentos"
OUT = RAIZ / "web" / "datos"
TIPOS = ["bases", "temario", "solicitud", "examen", "plantilla", "web", "seguimiento", "anterior"]
CONF = ["texto_boe", "boletin_citado", "anuncio_enlazado", "probable", "enlace_oficial", "mismo_cuerpo", "pendiente_analizar", "extracto_boe",
        "texto_boletin", "extracto_boletin"]


def main():
    urls, titulos, iu, it = [], [], {}, {}

    def tabla(v, lista, ind):
        if v not in ind:
            ind[v] = len(lista)
            lista.append(v)
        return ind[v]
    # Las convocatorias de otros boletines se identifican en la web por la URL de su anuncio
    url_pub = {}
    for f in glob.glob(str(RAIZ / "data" / "publicaciones" / "*.csv")):
        if not Path(f).name.startswith("boe-"):
            with open(f, newline="", encoding="utf-8") as fh:
                for p in csv.DictReader(fh):
                    url_pub[p["id"]] = re.sub(r"^https?://(www\.(?!boa\.))?", "", p["url_html"] or p["url_pdf"])  # como en web_datos.py (el BOA no responde sin www)
    conv = {}
    with gzip.open(DATA / "documentos.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            k = r["convocatoria"].replace("BOE-A-", "") if r["convocatoria"].startswith("BOE-A-") else url_pub.get(r["convocatoria"])
            if not k:
                continue
            u = -1 if r["url"].endswith(f"/pdfs/{r['convocatoria']}.pdf") else tabla(r["url"], urls, iu)
            conv.setdefault(k, []).append([TIPOS.index(r["tipo"]), tabla(r["titulo"], titulos, it), u, CONF.index(r["confianza"]), r["anio"]])
    with open(DATA / "cobertura.csv", newline="", encoding="utf-8") as fh:
        cob = list(csv.DictReader(fh))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "documentos.json", "w", encoding="utf-8") as f:
        f.write('{"tipos":' + json.dumps(TIPOS) + ',"confianza":' + json.dumps(CONF) + ',\n"cobertura":' + json.dumps(cob, ensure_ascii=False)
                + ',\n"urls":' + json.dumps(urls, ensure_ascii=False, separators=(",", ":"))
                + ',\n"titulos":' + json.dumps(titulos, ensure_ascii=False, separators=(",", ":"))
                + ',\n"conv":{\n' + ",\n".join(f'"{k}":' + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in conv.items()) + "}}\n")
    print(f"web/datos/documentos.json: {len(conv)} convocatorias, {os.path.getsize(OUT / 'documentos.json') / 1e6:.1f} MB", file=sys.stderr)


if __name__ == "__main__":
    main()
