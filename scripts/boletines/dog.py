"""DOG (Galicia): por día, índice del diario y páginas de las secciones «IV. Oposiciones y concursos» y «VI. Anuncios»."""
import datetime as dt, html, re
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.base import dias_recientes, guardar_json, agotado, marcas
from boletines.html_util import limpio, recorrer
from boletines.por_dia import items_por_dia

BOLETIN, CCAA = "dog", "12"
BASE = "https://www.xunta.gal/diario-oficial-galicia/mostrarContenido.do?paginaCompleta=false&idEstado=5&rutaRelativa=true&ruta="
PUB = "https://www.xunta.gal"


def secciones(txt):
    """Enlaces del índice: {'IV': 'SeccionesN_es.html', 'VI': ...}."""
    out = {}
    for m in re.finditer(r'ruta=(/\d{4}/\d{8}/Secciones\d+_es\.html)">\s*(IV|VI)\.', txt):
        out.setdefault(m.group(2), m.group(1))
    return out


def parsear_seccion(txt, d):
    out, sec, niv2, org = [], "", "", ""
    pats = {"n1": r'<p class="dog-toc-nivel-1">(.*?)</p>', "n2": r'<p class="dog-toc-nivel-2">(.*?)</p>',
            "org": r'<p class="dog-toc-organismo">(.*?)</p>',
            "a": r'<li class="dog-toc-sumario"><a href="(/dog/Publicados/[^"]+?)\.html"[^>]*>(.*?)</a>'}
    for n, m in recorrer(txt, pats):
        if n == "n1":
            sec, niv2, org = limpio(m.group(1)), "", ""
        elif n == "n2":
            niv2, org = limpio(m.group(1)), ""
        elif n == "org":
            org = limpio(m.group(1))
        else:
            titulo = limpio(m.group(2))
            if not es_empleo(titulo, sec.startswith("IV")):
                continue
            ruta = html.unescape(m.group(1))
            out.append({"id": "DOG-" + ruta.rsplit("/", 1)[-1].replace("_es", ""), "seccion": f"{sec} {niv2}".strip(),
                        "departamento": org, "epigrafe": niv2, "titulo": titulo,
                        "url_html": PUB + ruta + ".html", "url_pdf": PUB + ruta + ".pdf"})
    return out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    vacios, guardar = marcas(base / "sin_boletin.txt")
    hoy = dt.date.today()
    try:
        for d in dias_recientes(desde):
            if agotado(fin):
                break
            f = base / str(d.year) / f"{d:%Y%m%d}.json.gz"
            reciente = (hoy - d).days <= 2
            if (f.exists() or f"{d:%Y%m%d}" in vacios) and not reciente:
                continue
            ruta1 = f"/{d.year}/{d:%Y%m%d}/Secciones1_es.html"
            st, body = http(BASE + ruta1, timeout=90, pausa=0.3)
            txt = body.decode("utf-8", errors="replace") if st == 200 else ""
            if "dog-toc" not in txt:
                if st in (200, 404) and not reciente:
                    vacios.add(f"{d:%Y%m%d}")
                continue
            its, ok = [], True
            for clave, ruta in secciones(txt).items():
                if ruta != ruta1:
                    st, b = http(BASE + ruta, timeout=90, pausa=0.3)
                    if st != 200:
                        ok = False
                        break
                    t = b.decode("utf-8", errors="replace")
                else:
                    t = txt
                its += parsear_seccion(t, d)
            if ok:
                guardar_json(f, {"fecha": f"{d:%Y-%m-%d}", "items": its})
    finally:
        guardar()


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
