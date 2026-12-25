"""BOC (Canarias): índice HTML de cada boletín (/boc/AAAA/NNN/)."""
import datetime as dt, re
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.html_util import limpio, recorrer
from boletines.base import guardar_json, leer_json, agotado, marcas

BOLETIN, CCAA = "boc-canarias", "05"
URL = "https://www.gobiernodecanarias.org/boc/{}/{:03d}/"
MESES = {m: i for i, m in enumerate(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"], 1)}


def parsear(txt):
    f = re.search(r"(?:Lunes|Martes|Miércoles|Jueves|Viernes|Sábado|Domingo) (\d{1,2}) de (\w+) de (\d{4})", txt)
    fecha = f"{f.group(3)}-{MESES.get(f.group(2).lower(), 0):02d}-{int(f.group(1)):02d}" if f and f.group(2).lower() in MESES else ""
    seccion, admin, organismo, out = "", "", "", []
    pats = {"sec": r'<h3 class="titboc">(.*?)</h3>|<h4>([IVX]+\..*?)</h4>', "adm": r'<h4 class="administrations_title">(.*?)</h4>',
            "org": r"<h5>(.*?)</h5>", "disp": r'<li class="justificado_boc">(.*?)</li>'}
    for n, m in recorrer(txt, pats):
        if n == "sec":
            seccion, admin = limpio(m.group(1) or m.group(2)), ""
        elif n == "adm":
            admin = limpio(m.group(1))
        elif n == "org":
            organismo = limpio(m.group(1))
        else:
            c = m.group(1)
            a = re.findall(r'<a href="[^"]+\.pdf">(.*?)</a>', c, re.S)
            titulo = limpio(a[0]) if a else ""
            if not titulo or "nombramiento" in seccion.lower() or not es_empleo(titulo, "oposiciones" in seccion.lower()):
                continue
            cve = re.search(r"(BOC-A-\d{4}-\d+-\d+)", c)
            h = re.search(r'href="(/boc/\d{4}/\d+/\d+\.html)"', c)
            out.append({"id": cve.group(1) if cve else "", "seccion": seccion, "departamento": organismo, "epigrafe": admin, "titulo": titulo,
                        "url_pdf": f"https://sede.gobiernodecanarias.org/boc/{cve.group(1).lower()}.pdf" if cve else "",
                        "url_html": "https://www.gobiernodecanarias.org" + h.group(1) if h else ""})
    return fecha, out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    vacios, guardar = marcas(base / "sin_boletin.txt")
    hoy = dt.date.today()
    try:
        for anio in range(desde.year, hoy.year + 1):
            fallos = 0
            for num in range(1, 400):
                if agotado(fin) or fallos > 8:
                    break
                f = base / str(anio) / f"{num:03d}.json.gz"
                if f.exists():
                    fallos = 0
                    continue
                if f"{anio}-{num}" in vacios and anio != hoy.year:
                    fallos += 1
                    continue
                st, body = http(URL.format(anio, num), timeout=60, pausa=0.4)
                if st != 200 or b"justificado_boc" not in body:
                    vacios.add(f"{anio}-{num}")
                    fallos += 1
                    continue
                fallos = 0
                fecha, its = parsear(body.decode("utf-8", errors="replace"))
                guardar_json(f, {"fecha": fecha, "items": its})
    finally:
        guardar()


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*/*.json.gz")):
        b = leer_json(f)
        for it in b["items"]:
            it["fecha"] = b["fecha"]
            yield it
