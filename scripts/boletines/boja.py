"""BOJA (Andalucía): sección 2.2 «Oposiciones, concursos y otras convocatorias» de cada boletín (HTML)."""
import datetime as dt, html, re
from pathlib import Path
from comun import http
from boletines.base import guardar_json, leer_json, agotado, marcas

BOLETIN, CCAA = "boja", "01"
URL = "https://www.juntadeandalucia.es/boja/{}/{}/s53"


def parsear(txt, anio, num):
    m = re.search(r"BOJA n\S* (\d+) de (\d{2})/(\d{2})/(\d{4})", txt)
    fecha = f"{m.group(4)}-{m.group(3)}-{m.group(2)}" if m else ""
    out, organismo = [], ""
    for t in re.finditer(r'<p class="h5[^"]*">(.*?)</p>|<div class="item[^"]*">\s*<p>(.*?)</p>(.*?)<div class="clear">', txt, re.S):
        if t.group(1) is not None:
            organismo = html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip()
            continue
        titulo = html.unescape(re.sub(r"<[^>]+>", "", t.group(2))).strip()
        resto = t.group(3)
        pdf = re.search(r'href="([^"]+\.pdf)"', resto)
        h = re.search(r'href="(/boja/\d+/\d+/\d+)"', resto)
        out.append({"organismo": organismo, "titulo": titulo,
                    "pdf": f"https://www.juntadeandalucia.es/boja/{anio}/{num}/{pdf.group(1)}" if pdf and not pdf.group(1).startswith("http") else (pdf.group(1) if pdf else ""),
                    "html": "https://www.juntadeandalucia.es" + h.group(1) if h else ""})
    return fecha, out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    vacios, guardar = marcas(base / "sin_boletin.txt")
    hoy = dt.date.today()
    try:
        for anio in range(desde.year, hoy.year + 1):
            fallos = 0
            for num in range(1, 400):
                if agotado(fin) or fallos > 25:
                    break
                f = base / str(anio) / f"{num:03d}.json.gz"
                clave = f"{anio}-{num}" if anio >= 2022 else f"{anio}-{num}-v2"
                actual = anio == hoy.year
                if f.exists():
                    fallos = 0
                    continue
                if clave in vacios and not actual:
                    fallos += 1
                    continue
                st, body = http(URL.format(anio, num), timeout=60, pausa=0.3)
                if st == 404:  # hasta 2021 la sección se llamaba «s2.2»
                    st, body = http(URL.format(anio, num).replace("/s53", "/s2.2"), timeout=60, pausa=0.3)
                if st == 404 or not body:
                    vacios.add(clave)
                    fallos += 1
                    continue
                fallos = 0
                fecha, its = parsear(body.decode("utf-8", errors="replace"), anio, num)
                guardar_json(f, {"anio": anio, "numero": num, "fecha": fecha, "items": its})
    finally:
        guardar()


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*/*.json.gz")):
        b = leer_json(f)
        for i, x in enumerate(b["items"], 1):
            n = re.search(r"/(\d+)$", x["html"] or "")
            yield {"id": f"BOJA-{b['anio']}-{b['numero']}-{n.group(1) if n else i}", "fecha": b["fecha"],
                   "seccion": "2.2 Oposiciones, concursos y otras convocatorias", "departamento": x["organismo"],
                   "epigrafe": "", "titulo": x["titulo"], "url_html": x["html"], "url_pdf": x["pdf"]}
