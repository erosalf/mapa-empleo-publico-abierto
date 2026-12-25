"""BOIB (Illes Balears): calendario mensual -> boletines -> sección II, subsección «Oposiciones y concursos».
El BOIB es también el boletín provincial: incluye ayuntamientos, consells insulars y demás entes locales."""
import datetime as dt, re
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.base import guardar_json, leer_json, agotado, marcas
from boletines.html_util import limpio, recorrer

BOLETIN, CCAA, PROVINCIA = "boib", "04", "07"
BASE = "https://www.caib.es"
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}


def boletines_mes(anio, mes):
    """mes 1..12; el calendario del BOIB numera los meses desde 0."""
    st, b = http(f"{BASE}/eboibfront/es/{anio}/mes/{mes - 1}", timeout=60, pausa=0.3)
    if st != 200:
        return None
    return sorted({int(x) for x in re.findall(rf'/eboibfront/(?:es|ca)/{anio}/(\d+)/?"', b.decode("utf-8", "replace"))})


def parsear_seccion(txt):
    out, sub, org = [], "", ""
    pats = {"sub": r"<h3>(Subsecci[^<]*)</h3>", "org": r'<h3 class="organisme">(.*?)</h3>',
            "li": r'<ul class="resolucions">\s*<li>(.*?)</li>\s*</ul>\s*</li>'}
    for n, m in recorrer(txt, pats):
        if n == "sub":
            sub = limpio(m.group(1))
        elif n == "org":
            s = re.search(r"<strong>(.*?)</strong>", m.group(1), re.S)
            org = limpio(s.group(1) if s else m.group(1))
        else:
            if "oposiciones" not in sub.lower():
                continue
            c = m.group(1)
            t = re.search(r"<p>(.*?)</p>", c, re.S)
            titulo = limpio(t.group(1)) if t else ""
            if not titulo or not es_empleo(titulo, True):
                continue
            h = re.search(r'href="(https?://www\.caib\.es/eboibfront/es/\d+/\d+/(\d+)/[^"]*)"\s*class="html"', c)
            p = re.search(r"href='(/eboibfront/pdf/[^']+)'", c)
            out.append({"id": f"BOIB-{h.group(2)}" if h else "", "seccion": f"II. {sub}", "departamento": org.title() if org.isupper() else org,
                        "epigrafe": "", "titulo": titulo, "url_html": h.group(1) if h else "", "url_pdf": BASE + p.group(1) if p else ""})
    return out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    hechos, guardar = marcas(base / "meses.txt")
    hoy = dt.date.today()
    try:
        for anio in range(desde.year, hoy.year + 1):
            for mes in range(1, 13):
                if agotado(fin) or dt.date(anio, mes, 1) > hoy:
                    return
                clave = f"{anio}-{mes:02d}"
                cerrado = (hoy - dt.date(anio, mes, 1)).days > 40
                if clave in hechos and cerrado:
                    continue
                ids = boletines_mes(anio, mes)
                if ids is None:
                    continue
                completo = True
                for i in ids:
                    if agotado(fin):
                        return
                    f = base / str(anio) / f"{i}.json.gz"
                    if f.exists():
                        continue
                    st, b = http(f"{BASE}/eboibfront/es/{anio}/{i}/", timeout=60, pausa=0.3)
                    txt = b.decode("utf-8", "replace") if st == 200 else ""
                    m = re.search(r"BOIB N[úu]m\.\s*(\d+)\s*-\s*(\d{1,2})\s*/\s*(\w+)\s*/\s*(\d{4})", txt)
                    if not m or m.group(3).lower() not in MESES:
                        completo = False
                        continue
                    fecha = f"{m.group(4)}-{MESES[m.group(3).lower()]:02d}-{int(m.group(2)):02d}"
                    its = []
                    s2 = re.search(rf'href="(/eboibfront/es/{anio}/{i}/seccion-ii-[^"]+)"', txt)
                    if s2:
                        st, b = http(BASE + s2.group(1), timeout=60, pausa=0.3)
                        if st != 200:
                            completo = False
                            continue
                        its = parsear_seccion(b.decode("utf-8", "replace"))
                    for k, x in enumerate(its):
                        x["id"] = x["id"] or f"BOIB-{i}-{k}"
                    guardar_json(f, {"id": i, "numero": m.group(1), "fecha": fecha, "items": its})
                if completo:
                    hechos.add(clave)
    finally:
        guardar()


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*/*.json.gz")):
        b = leer_json(f)
        for it in b["items"]:
            it.setdefault("fecha", b["fecha"])
            yield it
