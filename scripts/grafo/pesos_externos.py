"""Peso de los temas de los temarios externos (scripts/temarios/externos.py), que examen.py no puede leer del BOE.

Entrada: referencia/pesos_externos.csv (convocatoria, bloque, peso, fuente, nota): parte de la nota de la oposición (0-1)
que corresponde a cada bloque del temario. Se reparte por igual entre los temas del bloque.
Salida: sustituye o añade las filas de esas convocatorias en data/grafo/tema_peso.csv.gz. Se puede repetir.
Uso: python3 scripts/grafo/pesos_externos.py   (después de examen.py y antes de construir.py)
"""
import csv, gzip, sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
P = RAIZ / "data/grafo/tema_peso.csv.gz"
csv.field_size_limit(10**8)

peso = {(r["convocatoria"], r["bloque"]): r for r in csv.DictReader(open(RAIZ / "referencia/pesos_externos.csv", encoding="utf-8"))}
convs = {c for c, _ in peso}
with gzip.open(P, "rt", encoding="utf-8", newline="") as f:
    filas = [r for r in csv.DictReader(f) if r["temario"].split("#")[0] not in convs]
with gzip.open(RAIZ / "data/temarios/temas.csv.gz", "rt", encoding="utf-8", newline="") as f:
    temas = [r for r in csv.DictReader(f) if r["temario"] in convs]
n = Counter((t["temario"], t["bloque"]) for t in temas)
orden = Counter()
for t in temas:
    orden[t["temario"]] += 1
    r = peso.get((t["temario"], t["bloque"]))
    filas.append({"temario": t["temario"], "i": orden[t["temario"]], "n": t["n"],
                  "peso": round(float(r["peso"]) / n[(t["temario"], t["bloque"])], 6) if r else "", "fuente": r["fuente"] if r else "sin_bases"})
with gzip.open(P, "wt", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, ["temario", "i", "n", "peso", "fuente"])
    w.writeheader()
    w.writerows(filas)
print(f"Pesos externos: {len(temas)} temas de {len(convs)} convocatorias", file=sys.stderr)
