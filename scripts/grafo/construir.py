"""Junta las piezas del grafo y prepara la búsqueda inversa ley → convocatorias, ordenada por peso real.

Entrada (data/grafo/): tema_norma.csv.gz (normas.py), normas.csv + normas_ficha.csv (normas_boe.py),
tema_peso.csv.gz + examen.csv (examen.py), y data/temarios/temarios.csv.
Salida (data/grafo/):
  norma_convocatoria.csv.gz convocatoria, temario, norma, boe_id, temas, peso, fuente, aviso
      peso   = parte de la nota de la oposición que depende de temas que citan esa norma (0-1)
      fuente = bases (reparto leído en las bases) | estimado (reparto uniforme) | sin_peso (está en el
               temario pero ningún ejercicio que puntúa lo examina) | sin_bases (no se pudieron leer)
      aviso  = «derogada» cuando la norma ya no está vigente
  normas_web.json.gz       una entrada por norma con su ficha y sus convocatorias (para la web)
  resumen.json
Uso: python3 scripts/grafo/construir.py
"""
import csv, gzip, json
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
G = RAIZ / "data/grafo"
ORDEN_FUENTE = {"bases": 0, "estimado": 1, "sin_peso": 2, "sin_bases": 3}


def leer(p):
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    fichas = {r["norma"]: r for r in leer(G / "normas_ficha.csv")}
    temarios = {r["temario"]: r for r in leer(RAIZ / "data/temarios/temarios.csv")}
    peso = {}
    for r in leer(G / "tema_peso.csv.gz"):
        peso[(r["temario"], r["i"])] = (float(r["peso"]) if r["peso"] else None, r["fuente"])
    # una misma norma puede tener dos claves («ley 3/2007» mal escrita y «lo 3/2007»): se une por boe_id
    canon = {}
    for k, f in fichas.items():
        canon[k] = f["boe_id"] or k
    nombre_canon = {}
    for k, f in fichas.items():
        c = canon[k]
        if c not in nombre_canon or len(k) < len(nombre_canon[c]):
            nombre_canon[c] = k

    acc = defaultdict(lambda: {"temas": 0, "peso": 0.0, "fuentes": set()})
    for r in leer(G / "tema_norma.csv.gz"):
        c = canon.get(r["norma"], r["norma"])
        tem = r["temario"]
        a = acc[(tem, c)]
        a["temas"] += 1
        v, fu = peso.get((tem, r["i"]), (None, "sin_bases"))
        if v:
            a["peso"] += v
        a["fuentes"].add(fu)

    filas = []
    for (tem, c), a in acc.items():
        fu = min(a["fuentes"], key=lambda x: ORDEN_FUENTE.get(x, 9))
        if a["peso"] == 0 and fu in ("bases", "estimado"):
            fu = "sin_peso"
        k = nombre_canon.get(c, c)
        fi = fichas.get(k, {})
        filas.append({"convocatoria": tem.split("#")[0], "temario": tem, "norma": k, "boe_id": fi.get("boe_id", ""),
                      "temas": a["temas"], "peso": round(a["peso"], 4) if fu in ("bases", "estimado", "sin_peso") else "",
                      "fuente": fu, "aviso": "derogada" if fi.get("vigente") == "no" else ""})
    filas.sort(key=lambda x: (x["norma"], -(x["peso"] or 0)))
    with gzip.open(G / "norma_convocatoria.csv.gz", "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    web = defaultdict(lambda: {"convocatorias": []})
    for x in filas:
        e = web[x["norma"]]
        if "titulo" not in e:
            fi = fichas.get(x["norma"], {})
            e.update({"norma": x["norma"], "titulo": fi.get("titulo", ""), "boe_id": fi.get("boe_id", ""),
                      "url": fi.get("url", ""), "vigente": fi.get("vigente", ""),
                      "sustituida_por": fi.get("sustituida_por", ""), "ambito": fi.get("ambito", "")})
        t = temarios.get(x["temario"], {})
        e["convocatorias"].append({"temario": x["temario"], "fecha": t.get("fecha", ""), "entidad": t.get("entidad", ""),
                                   "puesto": t.get("puesto", ""), "temas": x["temas"], "peso": x["peso"], "fuente": x["fuente"]})
    out = sorted(web.values(), key=lambda e: -len(e["convocatorias"]))
    with gzip.open(G / "normas_web.json.gz", "wt", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))

    fu = defaultdict(int)
    for x in filas:
        fu[x["fuente"]] += 1
    res = {"enlaces_temario_norma": len(filas), "normas": len(out), "por_fuente": dict(fu),
           "con_aviso_derogada": sum(1 for x in filas if x["aviso"])}
    (G / "resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
