"""BOME (Melilla): página de cada boletín (bomemelilla.es/bome/BOME-B-AAAA-NNNN), numeración correlativa entre años."""
import datetime as dt, re
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.base import guardar_json, leer_json, agotado, marcas
from boletines.html_util import limpio, recorrer

BOLETIN, CCAA, PROVINCIA = "bome", "19", "52"
BASE = "https://bomemelilla.es"
PRIMERO = 5820  # primeros días de enero de 2021
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}


def parsear(txt, num):
    m = re.search(r"BOME\s+N[ºo°]\s*\d+\s+del\s+\w+,\s*(\d{1,2}) de (\w+) de (\d{4})", txt)
    if not m or m.group(2).lower() not in MESES:
        return None
    fecha = f"{m.group(3)}-{MESES[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    out, org = [], ""
    pats = {"org": r'<h4 class="text-uppercase h5">(.*?)</h4>',
            "art": r'\(CVE:\s*(BOME-A-\d+-\d+)\s*\).*?<blockquote[^>]*>(.*?)</blockquote>(.*?)</li>'}
    for n, x in recorrer(txt, pats):
        if n == "org":
            org = limpio(x.group(1))
            continue
        titulo = limpio(x.group(2))
        if not es_empleo(titulo):
            continue
        h = re.search(r"href='(/bome/BOME-B-\d+-\d+/articulo/\d+)'", x.group(3))
        out.append({"id": x.group(1), "seccion": "", "departamento": org.title() if org.isupper() else org, "epigrafe": "",
                    "titulo": titulo, "url_html": BASE + h.group(1) if h else "", "url_pdf": f"{BASE}/bome/descargar/{x.group(1)}.pdf"})
    return fecha, out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    vacios, guardar = marcas(base / "sin_boletin.txt")
    hechos = sorted((int(f.name.split(".")[0]), int(f.parent.name)) for f in base.glob("*/*.json.gz"))
    num, anio = (hechos[-1][0] - 3, hechos[-1][1]) if hechos else (PRIMERO, desde.year)
    fallos = 0
    try:
        while fallos < 8 and not agotado(fin):
            f_exist = list(base.glob(f"*/{num}.json.gz"))
            if f_exist:
                anio = int(f_exist[0].parent.name)
                num, fallos = num + 1, 0
                continue
            r = None
            for a in (anio, anio + 1):
                if a > dt.date.today().year or f"{a}-{num}" in vacios:
                    continue
                st, b = http(f"{BASE}/bome/BOME-B-{a}-{num}", timeout=60, pausa=0.3)
                if st == 200 and b:
                    r = parsear(b.decode("utf-8", "replace"), num)
                    if r:
                        anio = a
                        break
            if not r:
                fallos += 1
                num += 1
                continue
            fallos = 0
            guardar_json(base / str(anio) / f"{num}.json.gz", {"numero": num, "fecha": r[0], "items": r[1]})
            num += 1
    finally:
        guardar()


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*/*.json.gz")):
        b = leer_json(f)
        for it in b["items"]:
            it.setdefault("fecha", b["fecha"])
            yield it
