"""Recolector genérico de boletines con un sumario HTML por día (o por número de boletín)."""
import datetime as dt
from pathlib import Path
from comun import http
from boletines.base import dias_recientes, guardar_json, leer_json, agotado, marcas


def recoger_por_dia(cache, boletin, desde, fin, url_de_dia, parsear, codificacion="utf-8", pausa=0.4, sin_boletin=(404,)):
    """sin_boletin: códigos HTTP con los que la fuente indica que ese día no hay boletín (se responden sin reintentos)."""
    base = Path(cache) / boletin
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
            st, body = http(url_de_dia(d), timeout=90, pausa=pausa, intentos=1 if set(sin_boletin) - {404} else 4)
            if st in set(sin_boletin) - {404} and not body:  # un reintento para descartar fallos pasajeros
                st, body = http(url_de_dia(d), timeout=90, pausa=2, intentos=1)
            if st != 200 or not body:
                if st in sin_boletin and not reciente:
                    vacios.add(f"{d:%Y%m%d}")
                continue
            its = parsear(body.decode(codificacion, errors="replace"), d)
            if its is None:  # día sin boletín
                if not reciente:
                    vacios.add(f"{d:%Y%m%d}")
                continue
            guardar_json(f, {"fecha": f"{d:%Y-%m-%d}", "items": its})
    finally:
        guardar()


def items_por_dia(cache, boletin):
    for f in sorted((Path(cache) / boletin).glob("*/*.json.gz")):
        b = leer_json(f)
        for it in b["items"]:
            it.setdefault("fecha", b["fecha"])
            yield it
