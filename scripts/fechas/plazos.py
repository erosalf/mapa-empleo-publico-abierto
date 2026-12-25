"""Plazo de solicitud de una convocatoria a partir de su duración («veinte días hábiles») y la fecha de publicación.

El plazo empieza el día siguiente a la publicación (art. 30.4 de la Ley 39/2015). En días hábiles no cuentan sábados,
domingos ni festivos nacionales; si el último día de un plazo en días naturales es inhábil, pasa al siguiente hábil
(art. 30.5). No se tienen en cuenta los festivos autonómicos y locales, por eso la fecha final es aproximada.
"""
import datetime as dt
import re

NUM = {"un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
       "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "quine": 15,
       "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20, "vente": 20, "veinter": 20,
       "veintiuno": 21, "veintiun": 21, "veintidos": 22, "veintitres": 23, "veinticinco": 25, "veintinueve": 29,
       "treinta": 30, "cuarenta": 40, "cuarenta y cinco": 45, "sesenta": 60, "noventa": 90}


def _pascua(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(y, mes, dia)


_FEST = {}


def festivos(y):
    """Festivos nacionales comunes (sin los que cada comunidad traslada o sustituye)."""
    if y not in _FEST:
        fijos = [(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)]
        _FEST[y] = {dt.date(y, m, d) for m, d in fijos} | {_pascua(y) - dt.timedelta(days=2)}
    return _FEST[y]


def habil(d):
    return d.weekday() < 5 and d not in festivos(d.year)


def _sin_acentos(t):
    return t.lower().replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")


def duracion(texto):
    """'veinte días hábiles' -> (20, 'habiles'); '1 mes' -> (1, 'meses'); None si no se entiende."""
    t = _sin_acentos(texto or "").strip()
    m = re.match(r"^(\d{1,3}|[a-z]+(?: y [a-z]+)?)\d?\s+(dias?|mes(?:es)?)\s*(habiles|naturales)?", t)
    if not m:
        return None
    n = int(m.group(1)) if m.group(1).isdigit() else NUM.get(m.group(1))
    if not n or n > 120:
        return None
    if m.group(2).startswith("mes"):
        return n, "meses"
    return n, m.group(3) or "habiles"


def plazo(fecha_pub, texto):
    """(inicio, fin) del plazo como fechas ISO, o None."""
    du = duracion(texto)
    if not du:
        return None
    n, tipo = du
    pub = dt.date.fromisoformat(fecha_pub)
    ini = pub + dt.timedelta(days=1)
    if tipo == "habiles":
        while not habil(ini):
            ini += dt.timedelta(days=1)
        d, k = ini, 1
        while k < n:
            d += dt.timedelta(days=1)
            if habil(d):
                k += 1
        return ini.isoformat(), d.isoformat()
    if tipo == "meses":
        y, m = pub.year + (pub.month - 1 + n) // 12, (pub.month - 1 + n) % 12 + 1
        dia = pub.day
        while True:
            try:
                fin = dt.date(y, m, dia)
                break
            except ValueError:
                dia -= 1
    else:
        fin = pub + dt.timedelta(days=n)
    while not habil(fin):
        fin += dt.timedelta(days=1)
    return ini.isoformat(), fin.isoformat()


if __name__ == "__main__":
    for f, t in [("2026-12-17", "veinte días hábiles"), ("2026-03-27", "diez días hábiles"), ("2026-12-01", "veinte días naturales"),
                 ("2026-01-31", "1 mes"), ("2026-05-04", "veinte1 días hábiles"), ("2026-05-04", "de días hábiles")]:
        print(f, t, plazo(f, t))
