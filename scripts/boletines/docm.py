"""DOCM (Castilla-La Mancha): sumario HTML diario (cambiarBoletin.do?fecha=)."""
import re
from pathlib import Path
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.base import leer_json
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA = "docm", "08"
BASE = "https://docm.jccm.es/docm/"


def parsear(txt, d):
    if "tituloOrganismo" not in txt:
        return None
    if f"{d:%Y/%m/%d}" not in txt:  # devuelve el último boletín cuando la fecha no tiene
        return None
    seccion, sub, organismo, out = "", "", "", []
    pats = {"sec": r'<h3 class\s*=\s*"cabeceraCategoria">(.*?)</h3>', "sub": r"<li>([A-ZÁÉÍÓÚÑ ,.\-]{6,})\s*<div",
            "org": r'<h4 class\s*=\s*"tituloOrganismo">(.*?)</h4>', "disp": r'<div class\s*=\s*"disp_(\d+)">(.*?)</div>'}
    antiguo = 'class="disp_' not in txt.replace(" ", "")
    if antiguo:  # hasta 2022 cada disposición va en <p class="sumario"> sin bloque disp_N
        pats["disp"] = r'<p class\s*=\s*"sumario">(.*?)</p>(.*?)(?=<p class\s*=\s*"sumario"|<h4|<h3|</ol>)'
    for n, m in recorrer(txt, pats):
        if n == "sec":
            seccion, sub = limpio(m.group(1)), ""
        elif n == "sub":
            sub = limpio(m.group(1))
        elif n == "org":
            organismo = limpio(m.group(1))
        else:
            c = m.group(0) if antiguo else m.group(2)
            s = re.search(r'<p class\s*=\s*"sumario">(.*?)</p>', c, re.S)
            if not s:
                continue
            titulo = re.sub(r"\s*\[NID [^\]]+\]\s*$", "", limpio(s.group(1)))
            if not es_empleo(titulo, "OPOSICIONES" in sub.upper()):
                continue
            pdf = re.search(r'descargarArchivo\.do\?ruta=([^"&]+)', c)
            h = re.search(r"verArchivoHtml\.do\?ruta=([^'&]+)", c)
            nid = re.search(r"\[NID ([^\]]+)\]", limpio(s.group(1)))
            ident = (nid.group(1).replace("/", "-") if nid else f"{d:%Y%m%d}-{len(out)}") if antiguo else m.group(1)
            out.append({"id": f"DOCM-{ident}", "seccion": seccion, "departamento": organismo, "epigrafe": sub, "titulo": titulo,
                        "url_pdf": f"{BASE}descargarArchivo.do?ruta={pdf.group(1)}&tipo=rutaDocm" if pdf else "",
                        "url_html": f"{BASE}verArchivoHtml.do?ruta={h.group(1)}&tipo=rutaDocm" if h else ""})
    return out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    marca = base / "formato_antiguo_v2.txt"
    if base.exists() and not marca.exists():  # rehacer los días leídos con el parser que no entendía el formato antiguo
        for f in base.glob("*/*.json.gz"):
            if not leer_json(f)["items"]:
                f.unlink()
        marca.write_text("hecho\n")
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}cambiarBoletin.do?fecha={d:%Y%m%d}", parsear)


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
