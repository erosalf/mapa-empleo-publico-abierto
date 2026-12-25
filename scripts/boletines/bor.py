"""BOR (La Rioja): buscador del portal (listaAJAX), un día cada vez y todas sus páginas.
El BOR es también el boletín provincial: incluye ayuntamientos y demás entes locales de La Rioja."""
import datetime as dt, json, re, urllib.parse
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.base import dias_recientes, guardar_json, agotado, marcas
from boletines.html_util import limpio, recorrer
from boletines.por_dia import items_por_dia

BOLETIN, CCAA, PROVINCIA = "bor", "17", "26"
API = "https://web.larioja.org/apps/ckan-client/public/bor/listaAJAX"


def url_de(d, pagina):
    f = json.dumps({"fecha_publicacion": {"desde": f"{d:%d/%m/%Y}", "hasta": f"{d:%d/%m/%Y}"}}, separators=(",", ":"))
    return f"{API}?filtros={urllib.parse.quote(f)}&page={pagina}"


def parsear(contenido):
    total = re.search(r"de un total de <span>([\d.]+)</span>", contenido)
    out = []
    for li in re.findall(r"<li>(.*?)</li>", contenido, re.S):
        h6 = re.search(r"<h6>(.*?)</h6>", li, re.S)
        a = re.search(r'<a href="(https://ias1\.larioja\.org/boletin/[^"]+)">(.*?)</a>', li, re.S)
        n = re.search(r"boranuncio\?n=(anu-\d+)", li)
        if not a or not n:
            continue
        out.append({"organismo": limpio(h6.group(1)) if h6 else "", "titulo": limpio(a.group(2)), "pdf": a.group(1), "anuncio": n.group(1)})
    return int(total.group(1).replace(".", "")) if total else 0, out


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
            todos, pagina, total, ok = [], 1, None, True
            while total is None or len(todos) < total:
                st, b = http(url_de(d, pagina), timeout=60, pausa=0.3)
                if st != 200 or not b:
                    ok = False
                    break
                try:
                    contenido = json.loads(b.decode("utf-8", "replace")).get("content", "")
                except ValueError:
                    ok = False
                    break
                total, its = parsear(contenido)
                if not its:
                    break
                todos += its
                pagina += 1
                if pagina > 40:
                    break
            if not ok:
                continue
            if not todos:
                if not reciente:
                    vacios.add(f"{d:%Y%m%d}")
                continue
            out = [{"id": f"BOR-{x['anuncio']}", "seccion": "", "departamento": x["organismo"], "epigrafe": "", "titulo": x["titulo"],
                    "url_html": f"https://web.larioja.org/bor-portada/boranuncio?n={x['anuncio']}", "url_pdf": x["pdf"]}
                   for x in todos if es_empleo(x["titulo"])]
            guardar_json(f, {"fecha": f"{d:%Y-%m-%d}", "items": out})
    finally:
        guardar()


def items(cache):
    yield from items_por_dia(cache, BOLETIN)
