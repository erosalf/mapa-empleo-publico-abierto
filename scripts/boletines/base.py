"""Utilidades comunes a los recolectores de boletines autonómicos y provinciales.

Cada recolector es un módulo con:
- BOLETIN: id en referencia/boletines.csv; CCAA: código INE de la comunidad; PROVINCIA (opcional).
- recoger(cache, desde, fin): descarga incremental a cache/<BOLETIN>/ hasta la hora `fin` (time.time()).
- items(cache): genera dicts con id, fecha (AAAA-MM-DD), seccion, departamento (emisor), epigrafe, titulo,
  url_html, url_pdf y, si los da la fuente, n_plazas, sistema, personal, boletines_citados, texto.
"""
import datetime as dt, gzip, json, time
from pathlib import Path
from privacidad import limpia_obj


def dias(desde, hasta=None):
    d, h = desde, hasta or dt.date.today()
    while d <= h:
        yield d
        d += dt.timedelta(days=1)


def dias_recientes(desde):
    """Los mismos días, del último al primero: si el tiempo no llega, falta lo antiguo y no lo de hoy."""
    return reversed(list(dias(desde)))


def guardar_json(ruta, obj):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        json.dump(limpia_obj(obj), f, ensure_ascii=False)


def leer_json(ruta):
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        return json.load(f)


def agotado(fin):
    return time.time() > fin


def marcas(ruta):
    """Conjunto persistente de claves ya procesadas sin contenido (p. ej. días sin boletín)."""
    ruta = Path(ruta)
    s = set(ruta.read_text().split()) if ruta.exists() else set()
    return s, lambda: (ruta.parent.mkdir(parents=True, exist_ok=True), ruta.write_text("\n".join(sorted(s)) + "\n"))
