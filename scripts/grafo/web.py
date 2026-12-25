"""Datos de la vista «Leyes» y del peso en el examen para la web: web/datos/grafo.json.

  n   normas: [clave, título, url, vigente (1/0/null), título de la que la sustituye, ámbito,
      [[temario, temas, peso (0-1 o null), fuente]]]   ordenadas por número de convocatorias
  ex  convocatoria → ejercicios [[título, tipo, máximo, apto, cuenta, peso, cubre, reparto]]
  cat temario → [grupos, personal] (categoría laboral, categoria.py)
  tt  temario → [nº de temas, peso del temario en la nota (0-1), 1 si el peso sale de las bases,
      [[peso del tema o null, [normas]]]]  solo los temas que citan alguna norma
  af  temario → afines [[temario, contenidos comunes, cubre contenido, cubre norma, cubre materia]] (los 15 mejores)
  fuentes  códigos de fuente del peso
Uso: python3 scripts/grafo/web.py   (después de construir.py y coincidencias.py)
"""
import csv, gzip, json
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
G = RAIZ / "data/grafo"
OUT = RAIZ / "web/datos"
FUENTES = ["bases", "estimado", "sin_peso", "sin_bases"]


def leer(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def main():
    fichas = {r["norma"]: r for r in leer(G / "normas_ficha.csv")}
    titulo_boe = {}
    cat = RAIZ / ".cache-local/boe_consolidada.jsonl.gz"
    if cat.exists():
        with gzip.open(cat, "rt", encoding="utf-8") as f:
            for l in f:
                x = json.loads(l)
                titulo_boe[x["identificador"]] = x["titulo"]
    por_norma = defaultdict(list)
    for r in leer(G / "norma_convocatoria.csv.gz"):
        por_norma[r["norma"]].append([r["temario"], int(r["temas"]), float(r["peso"]) if r["peso"] != "" else None,
                                      FUENTES.index(r["fuente"]) if r["fuente"] in FUENTES else 3])
    n = []
    for k, cs in por_norma.items():
        fi = fichas.get(k, {})
        cs.sort(key=lambda c: (-(c[2] or 0), -c[1]))
        vig = {"si": 1, "no": 0}.get(fi.get("vigente", ""))
        sust = titulo_boe.get(fi.get("sustituida_por", ""), fi.get("sustituida_por", ""))
        n.append([k, fi.get("titulo", "") or k, fi.get("url", ""), vig, sust, fi.get("ambito", ""), cs])
    n.sort(key=lambda x: -len({c[0].split("#")[0] for c in x[6]}))
    ex = defaultdict(list)
    for r in leer(G / "examen.csv"):
        if r["tipo"] == "otro" and r["cuenta_en_nota"] != "si" and not r["max"]:
            continue  # menciones sueltas (p. ej. los ejercicios de un anexo de pruebas físicas)
        ex[r["convocatoria"]].append([r["titulo"][:140], r["tipo"], float(r["max"]) if r["max"] else None, r["apto"] == "si",
                                      r["cuenta_en_nota"] == "si", float(r["peso"] or 0), r["cubre"], r.get("reparto", "")])
    af = defaultdict(list)
    for r in leer(G / "afinidad.csv.gz"):
        if len(af[r["temario_a"]]) < 15:
            af[r["temario_a"]].append([r["temario_b"], int(r["contenidos_comunes"]), float(r["cubre_contenido"]),
                                       float(r["cubre_norma"]), float(r["cubre_materia"])])
    # por temario, cada tema con su peso y sus normas (índices de n): para calcular lo que ya domina alguien
    canon = {k: (f["boe_id"] or k) for k, f in fichas.items()}
    pos = {x[0]: i for i, x in enumerate(n)}
    pos_canon = {}
    for k in fichas:
        c = canon[k]
        if k in pos:
            pos_canon[c] = pos[k]
    peso_t, n_t, fuente_t = {}, defaultdict(int), {}
    for r in leer(G / "tema_peso.csv.gz"):
        n_t[r["temario"]] += 1
        if r["peso"] != "":
            peso_t[(r["temario"], r["i"])] = float(r["peso"])
            fuente_t[r["temario"]] = 1
    tot_temas = defaultdict(int)
    for r in leer(RAIZ / "data/temarios/temas.csv.gz"):
        tot_temas[r["temario"]] += 1
    temas_norma = defaultdict(lambda: defaultdict(set))
    for r in leer(G / "tema_norma.csv.gz"):
        i = pos_canon.get(canon.get(r["norma"], r["norma"]), pos.get(r["norma"]))
        if i is not None:
            temas_norma[r["temario"]][r["i"]].add(i)
    tt = {}
    for t, nt in tot_temas.items():
        tt[t] = [nt, 1 if t in fuente_t else 0, []]
    tot_peso = defaultdict(float)
    for (t, i), v in peso_t.items():
        tot_peso[t] += v
    for t, temas in temas_norma.items():
        if t not in tt:
            continue
        for i, ks in temas.items():
            w = peso_t.get((t, i)) if t in fuente_t else None
            tt[t][2].append([round(w, 5) if w is not None else None, sorted(ks)])
    for t in tt:
        tt[t].insert(1, round(tot_peso.get(t, 0.0), 4))
    OUT.mkdir(parents=True, exist_ok=True)
    # categoría laboral por temario (categoria.py): [grupos «A1|A2», personal «funcionario|laboral»]
    cat = {}
    p_cat = G / "temario_categoria.csv"
    if p_cat.exists():
        for r in csv.DictReader(open(p_cat, encoding="utf-8")):
            if r["grupos"] or r["personal"]:
                cat[r["temario"]] = [r["grupos"], r["personal"]]
    datos = {"fuentes": FUENTES, "n": n, "ex": ex, "af": af, "tt": tt, "cat": cat}
    (OUT / "grafo.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    print(f"grafo.json: {len(n)} normas, {len(ex)} convocatorias con examen, {len(af)} temarios con afines, "
          f"{(OUT / 'grafo.json').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
