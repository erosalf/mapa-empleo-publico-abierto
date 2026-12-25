"""BOP da Coruña: sumario HTML por día (bop.dacoruna.gal/bopportal/cambioBoletin?fechaInput=DD/MM/AAAA). Títulos en gallego."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio, nombre_local
from boletines.por_dia import recoger_por_dia, items_por_dia

BOLETIN, CCAA, PROVINCIA = "bop-15", "12", "15"
BASE = "https://bop.dacoruna.gal/bopportal/"


def parsear(txt, d):
    ruta = re.search(r'id="rutaRelativa" name="rutaRelativa" value="([^"]+)"', txt)
    if not ruta or ruta.group(1) != f"/publicado/{d:%Y/%m/%d}":
        return None
    out = []
    for b in re.findall(r'<div id\s*="\d+" class\s*=\s*"bloqueAnuncio">(.*?)</div>', txt, re.S):
        h3 = re.search(r'<h3 class\s*=\s*"tituloEdicto">(.*?)</h3>', b, re.S)
        h4 = re.search(r'<h4 class\s*=\s*"tituloEdicto">(.*?)</h4>', b, re.S)
        a = re.findall(r'<a href\s*=\s*"(\d{4}_\d+)\.pdf"[^>]*>(.*?)</a>', b, re.S)
        if len(a) < 2:
            continue
        titulo = limpio(a[1][1])
        persoal = bool(h4 and re.search(r"persoal|personal", h4.group(1), re.I))
        if re.search(r"nomeamento|nombramiento|delegaci[oó]n|cese", titulo, re.I) or not (es_empleo(titulo) or (persoal and re.search(r"praza|bases|convocatoria|proceso|lista|tribunal|oferta", titulo, re.I))):
            continue
        doc = a[0][0]
        out.append({"id": f"BOPC-{doc}", "seccion": limpio(h4.group(1)) if h4 else "",
                    "departamento": nombre_local(h3.group(1)) if h3 else "", "epigrafe": "", "titulo": titulo,
                    "url_html": f"{BASE[:-1]}{ruta.group(1)}/{doc}.html", "url_pdf": f"{BASE[:-1]}{ruta.group(1)}/{doc}.pdf"})
    return out


def recoger(cache, desde, fin):
    recoger_por_dia(cache, BOLETIN, desde, fin, lambda d: f"{BASE}cambioBoletin?fechaInput={d:%d/%m/%Y}", parsear,
                    sin_boletin=(404, 500))  # sin boletín ese día responde 500


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
