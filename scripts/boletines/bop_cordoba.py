"""BOP de Córdoba: sumario HTML por día (bop.dipucordoba.es/dia/DD-MM-AAAA)."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA, PROVINCIA = "bop-14", "01", "14"
BASE = "https://bop.dipucordoba.es"


S = r'((?:[^"\\]|\\.)*)'
RSC = {"sec": r'"h1",null,\{"className":"font-j","children":\["\w+"," - ","' + S + r'"\]',
       "emi": r'"className":"emisor","children":\[\["\$","h2",null,\{"children":"' + S + r'"\}',
       "an": r'"className":"announcement ?","children":\[\["\$","p",null,\{"children":\[" ","' + S + r'"\]\}\],.*?"href":"(/visor-pdf/[^"]+/(BOP-A-\d+-\d+)\.pdf)"'}


def parsear(txt, d):
    if "BOP-S-" not in txt and "Boletín completo BOP-" not in txt:
        return None
    out, sec, emisor = [], "", ""
    if 'class="announcement' not in txt:  # página sin renderizar: sólo trae los datos de React (RSC)
        txt = txt.replace('\\"', '"')
        pats = RSC
    else:
        pats = {"sec": r'<h1 class="font-j">(.*?)</h1>', "emi": r'<li class="emisor"><h2>(.*?)</h2>',
                "an": r'<li class="announcement[^"]*"><p>(.*?)</p>.*?href="(/visor-pdf/[^"]+/(BOP-A-\d+-\d+)\.pdf)"'}
    for n, m in recorrer(txt, pats):
        if n == "sec":
            sec = limpio(m.group(1).replace('\\"', '"'))
        elif n == "emi":
            emisor = limpio(m.group(1).replace('\\"', '"'))
        else:
            titulo = limpio(m.group(1).replace('\\"', '"'))
            if not es_empleo(titulo):
                continue
            out.append({"id": m.group(3), "seccion": sec, "departamento": emisor, "epigrafe": "", "titulo": titulo,
                        "url_html": f"{BASE}/dia/{d:%d-%m-%Y}", "url_pdf": BASE + m.group(2)})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}/dia/{d:%d-%m-%Y}", parsear)


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
