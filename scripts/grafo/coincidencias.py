"""Coincidencias entre temarios a tres niveles, ponderadas por el peso real de cada tema en el examen.

Para cada temario A y cada temario B que comparte con él contenidos poco comunes, se calcula qué parte de la
nota de A queda cubierta si se estudia B:
  cubre_contenido  suma del peso de los temas de A cuyo contenido canónico también está en B
  cubre_norma      ídem con las normas citadas (peso de A que depende de normas que B también pide)
  cubre_materia    solape por materia común (Constitución, procedimiento, igualdad…), mín(A, B) sumado
El peso de cada tema sale de tema_peso.csv.gz (bases); si no hay bases, cada tema pesa igual y la fila lo dice
(peso = uniforme). La relación no es simétrica: un temario de 20 temas cabe entero en uno de 90.

Además:
  familias.csv      grupos de temarios que se cubren mutuamente al menos un FAMILIA (contenido)
  puesto_nucleo.csv por puesto del catálogo (PR #4): normas y contenidos que aparecen en la mayoría de sus
                    temarios, con su peso medio en la nota

Entrada (data/grafo/): tema_contenido.csv.gz, contenidos.csv.gz, tema_norma.csv.gz, tema_peso.csv.gz,
  normas_ficha.csv; data/temarios/{temarios.csv, temas.csv.gz}; data/puestos/asignaciones.csv.gz si existe
  (si no, la ruta que se pase con --puestos).
Salida (data/grafo/): afinidad.csv.gz, familias.csv, puesto_nucleo.csv, coincidencias_resumen.json
Uso: python3 scripts/grafo/coincidencias.py [--puestos ruta/asignaciones.csv.gz]
"""
import csv, gzip, json, sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
G = RAIZ / "data/grafo"
DF_MAX = 250        # un contenido presente en más temarios no genera candidatos (pero sí cuenta al medir)
MIN_COMUNES = 2     # contenidos poco comunes compartidos para considerar el par
TOP = 40            # temarios afines que se guardan por temario
FAMILIA = 0.6


def leer(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        yield from csv.DictReader(f)


class UF(dict):
    def f(self, x):
        self.setdefault(x, x)
        while self[x] != x:
            self[x] = self[self[x]]
            x = self[x]
        return x

    def u(self, a, b):
        a, b = self.f(a), self.f(b)
        if a != b:
            self[max(a, b)] = min(a, b)


def main(args):
    ruta_p = RAIZ / "data/puestos/asignaciones.csv.gz"
    if "--puestos" in args:
        ruta_p = Path(args[args.index("--puestos") + 1])
    temarios = {r["temario"]: r for r in leer(RAIZ / "data/temarios/temarios.csv")}
    materia = {}
    orden = Counter()
    for r in leer(RAIZ / "data/temarios/temas.csv.gz"):
        orden[r["temario"]] += 1
        materia[(r["temario"], orden[r["temario"]])] = r["materia"] or "especifica"
    peso, fuente_t = {}, {}
    for r in leer(G / "tema_peso.csv.gz"):
        if r["peso"] != "":
            peso[(r["temario"], int(r["i"]))] = float(r["peso"])
            if r["fuente"] in ("bases", "estimado"):
                fuente_t[r["temario"]] = "bases"
    n_temas = orden

    def w(t, i):
        if t in fuente_t:
            return peso.get((t, i), 0.0)
        return 1.0 / n_temas[t]

    cont_de = defaultdict(dict)       # temario -> contenido -> peso
    for r in leer(G / "tema_contenido.csv.gz"):
        t, i = r["temario"], int(r["i"])
        cont_de[t][r["contenido"]] = cont_de[t].get(r["contenido"], 0.0) + w(t, i)
    canon = {r["norma"]: (r["boe_id"] or r["norma"]) for r in leer(G / "normas_ficha.csv")}
    norm_de = defaultdict(dict)
    for r in leer(G / "tema_norma.csv.gz"):
        t, i = r["temario"], int(r["i"])
        k = canon.get(r["norma"], r["norma"])
        norm_de[t][k] = norm_de[t].get(k, 0.0) + w(t, i)
    mat_de = defaultdict(Counter)
    for (t, i), m in materia.items():
        mat_de[t][m] += w(t, i)

    df = Counter()
    for t, cs in cont_de.items():
        for c in cs:
            df[c] += 1
    indice = defaultdict(list)
    for t, cs in cont_de.items():
        for c in cs:
            if 2 <= df[c] <= DF_MAX:
                indice[c].append(t)
    print(f"  temarios {len(cont_de)}, contenidos indexados {len(indice)}", file=sys.stderr)

    filas, uf = [], UF()
    cubre = {}
    for k, (a, ca) in enumerate(cont_de.items()):
        cand = Counter()
        for c in ca:
            for b in indice.get(c, ()):
                if b != a:
                    cand[b] += 1
        tot_a = sum(ca.values()) or 1.0
        res = []
        for b, n in cand.items():
            if n < MIN_COMUNES:
                continue
            cb = cont_de[b]
            comunes = [c for c in ca if c in cb]
            cc = sum(ca[c] for c in comunes) / tot_a
            na, nb = norm_de.get(a, {}), norm_de.get(b, {})
            tna = sum(na.values())
            cn = sum(v for x, v in na.items() if x in nb) / tna if tna else 0.0
            ma, mb = mat_de[a], mat_de[b]
            tma, tmb = sum(ma.values()) or 1.0, sum(mb.values()) or 1.0
            cm = sum(min(ma[x] / tma, mb[x] / tmb) for x in ma if x in mb)
            res.append((cc, b, len(comunes), cn, cm))
            cubre[(a, b)] = cc
        res.sort(reverse=True)
        for cc, b, nc, cn, cm in res[:TOP]:
            filas.append([a, b, nc, round(cc, 3), round(cn, 3), round(cm, 3),
                          "bases" if a in fuente_t else "uniforme"])
        if (k + 1) % 1000 == 0:
            print(f"  {k + 1}/{len(cont_de)}", file=sys.stderr)
    for (a, b), cc in cubre.items():
        if a < b and cc >= FAMILIA and cubre.get((b, a), 0) >= FAMILIA:
            uf.u(a, b)

    G.mkdir(parents=True, exist_ok=True)
    with gzip.open(G / "afinidad.csv.gz", "wt", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["temario_a", "temario_b", "contenidos_comunes", "cubre_contenido", "cubre_norma", "cubre_materia", "peso"])
        wr.writerows(filas)

    titulos = {r["contenido"]: r["titulo"] for r in leer(G / "contenidos.csv.gz")}
    fichas = {r["boe_id"] or r["norma"]: (r["titulo"] or r["norma"]) for r in leer(G / "normas_ficha.csv")}
    grupos = defaultdict(list)
    for t in cont_de:
        if t in uf:
            grupos[uf.f(t)].append(t)
    fam = []
    for g, ms in grupos.items():
        if len(ms) < 2:
            continue
        nucleo = Counter(c for t in ms for c in cont_de[t])
        comunes = [c for c, n in nucleo.most_common() if n >= 0.8 * len(ms)][:12]
        puesto = Counter(temarios.get(t, {}).get("puesto", "") for t in ms).most_common(1)[0][0]
        fam.append([len(ms), len({temarios.get(t, {}).get("entidad_uid", "") for t in ms}), puesto[:120],
                    " | ".join(titulos.get(c, c)[:90] for c in comunes[:6]), "|".join(sorted(ms))])
    fam.sort(reverse=True)
    with open(G / "familias.csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["familia", "temarios", "entidades", "puesto_mas_frecuente", "nucleo_comun", "miembros"])
        for k, x in enumerate(fam, 1):
            wr.writerow([k] + x)

    # núcleo por puesto del catálogo
    n_puestos = 0
    if ruta_p.exists():
        puesto_de = {}
        for r in leer(ruta_p):
            puesto_de.setdefault(r["id"], r["puesto_id"])
        por_puesto = defaultdict(list)
        for t in cont_de:
            p = puesto_de.get(t.split("#")[0])
            if p:
                por_puesto[p].append(t)
        with open(G / "puesto_nucleo.csv", "w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["puesto_id", "temarios", "tipo", "clave", "titulo", "presente_en", "peso_medio"])
            for p, ts in sorted(por_puesto.items(), key=lambda x: -len(x[1])):
                if len(ts) < 3:
                    continue
                n_puestos += 1
                for tipo, fuente, nombres in (("norma", norm_de, fichas), ("contenido", cont_de, titulos)):
                    cnt, pes = Counter(), defaultdict(float)
                    for t in ts:
                        tot = sum(cont_de[t].values()) or 1.0
                        for x, v in fuente.get(t, {}).items():
                            cnt[x] += 1
                            pes[x] += v / tot
                    for x, n in cnt.most_common(25):
                        if n < 0.3 * len(ts):
                            break
                        wr.writerow([p, len(ts), tipo, x, nombres.get(x, x)[:200], round(n / len(ts), 2), round(pes[x] / n, 4)])
    res = {"pares_afinidad": len(filas), "familias": len(fam), "temarios_en_familia": sum(x[0] for x in fam),
           "puestos_con_nucleo": n_puestos, "temarios_con_peso_de_bases": len(fuente_t)}
    (G / "coincidencias_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
