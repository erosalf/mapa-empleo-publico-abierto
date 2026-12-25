"""BON (Navarra): sumario de cada boletín (bon.navarra.es/es/boletin/-/sumario/AAAA/NNN)."""
import re
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.por_numero import recoger_por_numero, items_por_numero

BOLETIN, CCAA, PROVINCIA = "bon", "15", "31"
BASE = "https://bon.navarra.es/es"
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
LOCAL = re.compile(r"^(CONCEJO|MANCOMUNIDAD|AGRUPACI|CONSORCIO|JUNTA|COMUNIDAD|SERVICIO|FUNDACI|MANCOMUNIDAD|PARZONER|SOCIEDAD|UNI[OÓ]N|VALLE DE|AYUNTAMIENTO|ORGANISMO|PATRONATO|ENTIDAD|BARDENAS)", re.I)


def parsear(txt, anio, num):
    m = re.search(r"BOLET[IÍ]N N[ºo°]\s*(\d+)\s*-\s*(\d{1,2}) de (\w+) de (\d{4})", txt)
    if not m or m.group(3).lower() not in MESES:
        return None
    fecha = f"{m.group(4)}-{MESES[m.group(3).lower()]:02d}-{int(m.group(2)):02d}"
    ambito = seccion = organismo = ""
    out = []
    pats = {"amb": r'<p class="hd r-hn3 b-ambito">(.*?)</p>', "sec": r'<p class="hd r-hn4 b-seccion">(.*?)</p>',
            "den": r'<p class="hd r-hn\d b-denominacion">(.*?)</p>',
            "a": r'<a href="(https://bon\.navarra\.es/es/anuncio/-/texto/(\d+)/(\d+)/(\d+))"[^>]*>(.*?)</a>'}
    for n, x in recorrer(txt, pats):
        if n == "amb":
            ambito, seccion, organismo = limpio(x.group(1)), "", ""
        elif n == "sec":
            seccion, organismo = limpio(x.group(1)), ""
        elif n == "den":
            organismo = limpio(x.group(1))
        else:
            titulo = limpio(x.group(5))
            oposic = bool(re.search(r"oposiciones|concursos", seccion, re.I))
            if re.search(r"nombramiento|ceses", seccion, re.I) or not es_empleo(titulo, oposic):
                continue
            local = ambito.startswith("2")
            dep = organismo
            if local and dep and not LOCAL.match(dep):
                dep = f"Ayuntamiento de {dep.title()}"
            out.append({"id": f"BON-{x.group(2)}-{x.group(3)}-{x.group(4)}", "seccion": f"{ambito} / {seccion}".strip(" /"),
                        "departamento": dep or ("" if local else "Comunidad Foral de Navarra"), "epigrafe": "",
                        "titulo": titulo, "url_html": x.group(1), "url_pdf": ""})
    return fecha, out


def recoger(cache, desde, fin):
    recoger_por_numero(cache, BOLETIN, desde, fin, lambda a, n: f"{BASE}/boletin/-/sumario/{a}/{n}", parsear)


def items(cache):
    yield from items_por_numero(cache, BOLETIN)
