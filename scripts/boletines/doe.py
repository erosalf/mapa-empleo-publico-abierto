"""DOE (Extremadura): sumario HTML diario (ultimosdoe/mostrardoe.php)."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA = "doe", "11"
BASE = "https://doe.juntaex.es"


def parsear(txt, d):
    if "DOE4" not in txt:
        return None
    seccion, organismo, out = "", "", []
    pats = {"sec": r'<span class="(?:DOE6|d\d)">(.*?)</span>', "org": r'<p><span class="DOE2">([^<]*)</span></p>',
            "disp": r'<div class="justificado">(.*?)</div>'}
    for n, m in recorrer(txt, pats):
        if n == "sec":
            seccion = limpio(m.group(1))
        elif n == "org":
            organismo = limpio(m.group(1))
        else:
            c = m.group(1)
            t = re.search(r'class="DOE4">(.*?)</span>', c, re.S)
            if not t:
                continue
            ep = re.search(r'class="DOE2">(.*?)</span>', c, re.S)
            titulo = limpio(t.group(1))
            epi = ""
            epi = limpio(ep.group(1)) if ep else ""
            if "NOMBRAMIENTO" in seccion.upper() or not es_empleo(f"{epi} {titulo}", "OPOSICIONES" in seccion.upper()):
                continue
            pdf = re.search(r'href="(/pdfs/doe/[^"]+\.pdf)"', c)
            x = re.search(r'html\.php\?xml=(\d+)&(?:amp;)?anio=(\d+)&(?:amp;)?doe=(\w+)', c)
            out.append({"id": f"DOE-{x.group(1)}" if x else f"DOE-{d:%Y%m%d}-{len(out)}", "seccion": seccion, "departamento": organismo,
                        "epigrafe": limpio(ep.group(1)).rstrip(".- ") if ep else "", "titulo": titulo,
                        "url_pdf": BASE + pdf.group(1) if pdf else "",
                        "url_html": f"{BASE}/otrosFormatos/html.php?xml={x.group(1)}&anio={x.group(2)}&doe={x.group(3)}" if x else ""})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}/ultimosdoe/mostrardoe.php?fecha={d:%Y%m%d}&t=o", parsear)


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
