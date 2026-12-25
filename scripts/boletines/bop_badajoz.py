"""BOP de Badajoz: sumario HTML por día (dip-badajoz.es/bop/index.php?FechaSolicitada=AAAAMMDD)."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA, PROVINCIA = "bop-06", "11", "06"
BASE = "https://www.dip-badajoz.es/bop/"


def parsear(txt, d):
    if "sumario_dinamico" not in txt or f"FechaSolicitada={d:%Y%m%d}000000" not in txt:
        return None
    out, n1, n2, emisor = [], "", "", ""
    pats = {"n1": r'<summary class="nivel1"\s*>(.*?)</summary>', "n2": r'<p class="nivel2"\s*>(.*?)</p>',
            "n3": r'<p class="nivel3"\s*>(.*?)</p>',
            "an": r'<a href="(ventana_anuncio\.php\?id_anuncio=(\d+)[^"]*)"[^>]*>(.*?)</a></span>(?:<span class="Edicto_PDF"><a href="([^"]+)")?'}
    for n, m in recorrer(txt, pats):
        if n == "n1":
            n1, n2, emisor = limpio(m.group(1)), "", ""
        elif n == "n2":
            n2, emisor = limpio(m.group(1)), ""
        elif n == "n3":
            emisor = limpio(m.group(1))
        else:
            titulo = limpio(m.group(3))
            if not es_empleo(titulo):
                continue
            out.append({"id": f"BOP06-{m.group(2)}", "seccion": f"{n1} / {n2}".strip(" /"), "departamento": emisor or n2,
                        "epigrafe": "", "titulo": titulo, "url_html": BASE + m.group(1).replace("&amp;", "&"),
                        "url_pdf": (m.group(4) or "").strip()})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}index.php?FechaSolicitada={d:%Y%m%d}", parsear)


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
