#!/usr/bin/env python3
"""Avisa de las fuentes que llevan días sin traer nada nuevo: la tarea sale en verde aunque una web no responda.

Uso: frescura.py DATA [días]   (escribe avisos de GitHub Actions, uno por fuente)
"""
import csv, datetime as dt, sys
from collections import defaultdict
from pathlib import Path

LIMITE = int(sys.argv[2]) if len(sys.argv) > 2 else 10
hoy = dt.date.today()
ultima = defaultdict(str)
for anio in (hoy.year - 1, hoy.year):
    for f in (Path(sys.argv[1]) / "publicaciones").glob(f"*-{anio}.csv"):
        with open(f, newline="", encoding="utf-8") as fh:
            fechas = [r["fecha"] for r in csv.DictReader(fh) if r["fecha"] <= str(hoy)]
        nombre = f.stem.rsplit("-", 1)[0]
        ultima[nombre] = max([ultima[nombre], *fechas])
for nombre, fecha in sorted(ultima.items()):
    dias = (hoy - dt.date.fromisoformat(fecha)).days if fecha else None
    if dias is None or dias > LIMITE:
        print(f"::warning title={nombre} sin novedades::Última publicación: {fecha or 'ninguna'} ({dias} días)")
