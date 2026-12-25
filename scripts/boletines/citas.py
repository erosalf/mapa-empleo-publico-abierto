"""Traduce nombres o siglas de boletines (p. ej. «BOPB», «DOGC», «Butlletí Oficial de la Província de Girona») a ids de referencia/boletines.csv."""
import re
from comun import norm
from boe_texto import citas_boletin

SIGLAS = {"boe": "boe", "dogc": "dogc", "bopb": "bop-08", "bopt": "bop-43", "bopl": "bop-25", "bopg": "bop-17", "bop girona": "bop-17",
          "bop lleida": "bop-25", "bop tarragona": "bop-43", "bop barcelona": "bop-08", "boja": "boja", "bocm": "bocm", "dogv": "dogv"}


def a_boletin(nombre):
    n = norm(nombre)
    if not n:
        return ""
    if n in SIGLAS:
        return SIGLAS[n]
    c = citas_boletin(n)
    if c:
        return c[0][0]
    if "estado" in n:
        return "boe"
    return re.sub(r"[^a-z0-9]+", "-", n)[:30]
