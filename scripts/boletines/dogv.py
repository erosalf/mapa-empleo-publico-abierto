"""DOGV (Comunitat Valenciana): API JSON del portal (dogv.gva.es/dogv-portal/dogv?date=AAAA-MM-DD)."""
import json
from clasificar import es_empleo
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA = "dogv", "10"
API = "https://dogv.gva.es/dogv-portal/dogv"


def parsear(txt, d):
    try:
        j = json.loads(txt)
    except ValueError:
        return None
    disp = j.get("disposiciones") or []
    if not disp:
        return None
    out = []
    for x in disp:
        sec = (x.get("seccion") or {}).get("descripcion", "")
        titulo = x.get("titulo") or ""
        if sec.startswith("I.") or not es_empleo(titulo):
            continue
        cod = x.get("codigoInsercion") or ""
        out.append({"id": f"DOGV-{cod.replace('/', '-')}" if cod else f"DOGV-{x.get('id')}", "seccion": sec,
                    "departamento": x.get("organismo") or "", "epigrafe": "", "titulo": titulo,
                    "url_html": f"https://dogv.gva.es/es/resultat-dogv?signatura={cod}" if cod else "",
                    "url_pdf": "https://dogv.gva.es/datos" + x["urlPdf"] if x.get("urlPdf") else ""})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{API}?date={d:%Y-%m-%d}&lang=es_es", parsear)


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
