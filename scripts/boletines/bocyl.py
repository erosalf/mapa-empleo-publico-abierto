"""BOCYL (Castilla y León): CSV de datos abiertos con todas las disposiciones desde 2020 (CC BY 4.0)."""
import csv, io, re
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.base import guardar_json, leer_json

BOLETIN, CCAA = "bocyl", "07"
URL = "https://datosabiertos.jcyl.es/web/jcyl/risp/es/sector-publico/bocyl/1284948181134.csv"


def recoger(cache, desde, fin):
    st, body = http(URL, timeout=600)
    if st != 200 or not body:
        raise RuntimeError(f"BOCYL: error {st}")
    filas = list(csv.reader(io.StringIO(body.decode("cp1252", errors="replace")), delimiter="#"))
    cab, out = filas[0], []
    for f in filas[1:]:
        if len(f) < 16:
            continue
        d, m, a = (f[1].split("/") + ["", "", ""])[:3]
        if not a or f"{a}-{m}-{d}" < str(desde):
            continue
        apartado = f[4]
        personal = "oposiciones y concursos" in apartado.lower()
        if not es_empleo(f[10], personal):
            continue
        out.append({"fecha": f"{a}-{m}-{d}", "seccion": f[2], "subseccion": f[3], "apartado": apartado,
                    "organismo": f[5], "suborganismo": f[6], "rango": f[7], "titulo": f[10],
                    "pdf": f[13], "xml": f[14], "html": f[15]})
    guardar_json(Path(cache) / BOLETIN / "disposiciones.json.gz", out)


def items(cache):
    ruta = Path(cache) / BOLETIN / "disposiciones.json.gz"
    if not ruta.exists():
        return
    for r in leer_json(ruta):
        m = re.search(r"(BOCYL-D-\d+(?:-\d+)+)", r["xml"] or r["pdf"] or "")
        yield {"id": m.group(1) if m else f"BOCYL-{r['fecha']}-{abs(hash(r['titulo'])) % 10**8}",
               "fecha": r["fecha"], "seccion": r["seccion"], "departamento": " ".join(x for x in (r["organismo"], r["suborganismo"]) if x),
               "epigrafe": r["apartado"], "titulo": r["titulo"], "url_html": r["html"], "url_pdf": r["pdf"]}
