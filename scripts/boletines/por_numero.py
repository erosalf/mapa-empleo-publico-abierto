"""Recolector genérico de boletines con un sumario por número (AAAA/NNN), sin calendario previo."""
import datetime as dt
from pathlib import Path
from comun import http
from boletines.base import guardar_json, leer_json, agotado, marcas


def recoger_por_numero(cache, boletin, desde, fin, url_de, parsear, max_num=400, max_fallos=25, codificacion="utf-8", pausa=0.3):
    """parsear(txt, anio, num) -> (fecha 'AAAA-MM-DD', items) o None si la página no es un boletín."""
    base = Path(cache) / boletin
    vacios, guardar = marcas(base / "sin_boletin.txt")
    hoy = dt.date.today()
    try:
        for anio in range(desde.year, hoy.year + 1):
            fallos = 0
            for num in range(1, max_num):
                if agotado(fin) or fallos > max_fallos:
                    break
                f = base / str(anio) / f"{num:03d}.json.gz"
                clave = f"{anio}-{num}"
                if f.exists():
                    fallos = 0
                    continue
                if clave in vacios and anio < hoy.year - 1:  # los números de este año y del anterior pueden haberse publicado después
                    fallos += 1
                    continue
                st, body = http(url_de(anio, num), timeout=60, pausa=pausa)
                r = parsear(body.decode(codificacion, errors="replace"), anio, num) if st == 200 and body else None
                if not r or not r[0]:
                    if st in (200, 404):
                        vacios.add(clave)
                    fallos += 1
                    continue
                fallos = 0
                guardar_json(f, {"anio": anio, "numero": num, "fecha": r[0], "items": r[1]})
    finally:
        guardar()


def items_por_numero(cache, boletin):
    for f in sorted((Path(cache) / boletin).glob("*/*.json.gz")):
        b = leer_json(f)
        for it in b["items"]:
            it.setdefault("fecha", b["fecha"])
            yield it
