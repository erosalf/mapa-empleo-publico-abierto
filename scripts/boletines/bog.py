"""BOG (Gipuzkoa): sumario HTML estático por día (gao-bog/castell/bog/AAAA/MM/DD/bcAAMMDD.htm)."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA, PROVINCIA = "bog", "16", "20"
BASE = "https://egoitza.gipuzkoa.eus/gao-bog/castell/bog/"


def parsear(txt, d):
    if 'id="secciones"' not in txt:
        return None
    txt = txt[txt.find('id="secciones"'):]
    out, sec, org = [], "", ""
    pats = {"sec": r'<li class="seccion">\s*<p>(.*?)</p>', "org": r'<li class="organismo">\s*<a name="\d+">(.*?)</a>',
            "an": r'<div class="titulo_anuncio">(.*?)</div>\s*<div class="enlace_html">\s*<a class="descarga_html" href="[./]*castell/bog/([^"]+)\.htm"'}
    for n, m in recorrer(txt, pats):
        if n == "sec":
            sec = re.sub(r"^\d+\.\s*", "", limpio(m.group(1)))
        elif n == "org":
            org = limpio(m.group(1))
        else:
            titulo = limpio(m.group(1))
            if not es_empleo(titulo):
                continue
            ruta = m.group(2)
            out.append({"id": "BOG-" + ruta.rsplit("/", 1)[-1], "seccion": sec, "departamento": org.title() if org.isupper() else org,
                        "epigrafe": "", "titulo": titulo, "url_html": BASE + ruta + ".htm", "url_pdf": BASE + ruta + ".pdf"})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}{d:%Y/%m/%d}/bc{d:%y%m%d}.htm", parsear, codificacion="iso-8859-15")


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
