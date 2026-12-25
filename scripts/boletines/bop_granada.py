"""BOP de Granada: listado HTML por día (bop.dipgra.es/publica/consulta-de-bops/buscador/BOP-DD-MM-AAAA/)."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA, PROVINCIA = "bop-18", "01", "18"
BASE = "https://bop.dipgra.es"


def parsear(txt, d):
    if "titulo-bop" not in txt:
        return None
    out = []
    for li in re.findall(r'<li class="elementoListado.*?</li>', txt, re.S):
        a = re.search(r'<a href="([^"]+)"[^>]*class="enlace_elemento"', li)
        t = re.search(r'<h3 class="titulo_elemento">(.*?)</h3>', li, re.S)
        if not a or not t:
            continue
        titulo = limpio(t.group(1))
        if not es_empleo(titulo):
            continue
        org = re.search(r'campo_1">\s*<div class="container">(.*?)</div>', li, re.S)
        cve = re.search(r'campo_3">(.*?)</div>', li, re.S)
        out.append({"id": limpio(cve.group(1)) if cve else a.group(1), "seccion": "", "departamento": limpio(org.group(1)) if org else "",
                    "epigrafe": "", "titulo": titulo, "url_html": BASE + a.group(1), "url_pdf": ""})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}/publica/consulta-de-bops/buscador/BOP-{d:%d-%m-%Y}/", parsear)


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
