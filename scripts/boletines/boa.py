"""BOA (Aragón): servicio BRSCGI con salida JSON por fecha de publicación."""
import json, re
from pathlib import Path
from comun import http
from boe_texto import analizar_texto
from clasificar import es_empleo
from boletines.base import dias_recientes, guardar_json, leer_json, agotado, marcas

BOLETIN, CCAA = "boa", "02"
URL = ("https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VERLST&BASE=BZHT&DOCS=1-1000&SEC=OPENDATABOAJSON"
       "&OUTPUTMODE=JSON&SEPARADOR=&PUBL={}")

# Cada boletín está en su base: el mismo DOCN en otra abre un anuncio distinto. Los BOP van en las secciones VI a VIII.
BASES = {"VI": "BOPH", "VII": "BOPT", "VIII": "BOPZ"}


def base_docn(seccion):
    return BASES.get((seccion or "").split(".")[0].strip(), "BZHT")


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    vacios, guardar = marcas(base / "sin_boletin.txt")
    import datetime as dt
    hoy = dt.date.today()
    try:
        for d in dias_recientes(desde):
            f = base / str(d.year) / f"{d:%Y%m%d}.json.gz"
            reciente = (hoy - d).days <= 2
            if agotado(fin):
                break
            if (f.exists() or f"{d:%Y%m%d}" in vacios) and not reciente:
                continue
            st, body = http(URL.format(f"{d:%Y%m%d}"), timeout=120, pausa=0.3)
            if st != 200:
                continue
            txt = body.decode("latin-1").strip()
            if not txt.startswith("["):
                if not reciente:
                    vacios.add(f"{d:%Y%m%d}")
                continue
            try:
                docs = json.loads(txt, strict=False)
            except json.JSONDecodeError:
                limpio_ = re.sub(r"[\x00-\x1f]", " ", txt)
                limpio_ = re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", limpio_)  # barras invertidas sueltas
                try:
                    docs = json.loads(limpio_, strict=False)
                except json.JSONDecodeError:
                    continue
            sel = []
            for x in docs:
                personal = "oposicion" in (x.get("Subseccion") or "").lower().replace("ó", "o")
                if es_empleo(x.get("Titulo", ""), personal):
                    sel.append({k: x.get(k, "") for k in ("DOCN", "FechaPublicacion", "Numeroboletin", "Seccion", "Subseccion", "Rango", "Emisor", "Titulo", "UriEli")}
                               | {"analisis": analizar_texto((x.get("Texto") or "")[:4000])})  # el texto no se guarda: trae listas de aspirantes
            if not docs and not reciente:
                vacios.add(f"{d:%Y%m%d}")
            guardar_json(f, sel)
    finally:
        guardar()


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*/*.json.gz")):
        for x in leer_json(f):
            fp = x["FechaPublicacion"]
            yield {"id": f"BOA-{x['DOCN']}", "fecha": f"{fp[:4]}-{fp[4:6]}-{fp[6:8]}", "seccion": x["Seccion"],
                   "departamento": x["Emisor"], "epigrafe": x["Subseccion"], "titulo": x["Titulo"],
                   "url_html": x["UriEli"] or f"https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VERDOC&BASE={base_docn(x['Seccion'])}&DOCN={x['DOCN']}",
                   "url_pdf": "", "analisis": x.get("analisis") or {}}
