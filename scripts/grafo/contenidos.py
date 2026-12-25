"""Contenidos canónicos: agrupa los temas de todos los temarios que dicen lo mismo con otras palabras.

Cada tema se reduce a su conjunto de palabras con contenido (sin artículos ni preposiciones; los números de
norma como «39/2015» cuentan como palabra). Dos temas son el mismo contenido si su parecido Jaccard es al
menos UMBRAL. Para no comparar todos con todos se usa MinHash con bandas (LSH), solo con la biblioteca estándar.
El título del contenido es la redacción más repetida (a igualdad, la más corta).

Entrada: data/temarios/temas.csv.gz. Salida en data/grafo/:
  contenidos.csv.gz      contenido, titulo, materia, temas, temarios, convocatorias, normas
  tema_contenido.csv.gz  temario, i, contenido, parecido (Jaccard con el título del contenido)
Uso: python3 scripts/grafo/contenidos.py
"""
import csv, gzip, hashlib, json, re, struct, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from privacidad import limpia

RAIZ = Path(__file__).resolve().parent.parent.parent
G = RAIZ / "data/grafo"
UMBRAL = 0.6
NH, BANDAS = 64, 16          # 16 bandas de 4 filas: probabilidad de ser candidato 50 % hacia Jaccard 0,5
FILAS = NH // BANDAS
VACIAS = set("""a al ante bajo con contra de del desde durante e el en entre hacia hasta la las lo los mediante o
para por segun sin sobre su sus tras u un una unos unas y que se como sus este esta estos estas otro otros otras
cual cuales dicho dicha i els les amb per dels sobre seu seva als en na no da das dos do ou co coa cos un unha
especial referencia especialmente concepto conceptos clases clase principios caracteristicas aspectos generales
general regimen nocion nociones tipos breve breves""".split())


def plano(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", (s or "").lower()) if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9/ñ]+", " ", s)
    return s


def palabras(texto):
    ws = set()
    for w in plano(texto).split():
        w = w.strip("/")
        if len(w) < 3 and not re.match(r"\d", w) or w in VACIAS:
            continue
        if re.fullmatch(r"\d{1,2}", w):  # números sueltos («tema 3») no dicen nada del contenido
            continue
        ws.add(w[:12])  # recorte: «administrativo» y «administrativa» casan
    return frozenset(ws)


_cache = {}


def hashes(w):
    h = _cache.get(w)
    if h is None:
        b = b"".join(hashlib.blake2b(f"{k}:{w}".encode(), digest_size=64).digest() for k in range(NH * 4 // 64))
        h = struct.unpack(f"<{NH}I", b)
        _cache[w] = h
    return h


def minhash(ws):
    vs = [hashes(w) for w in ws]
    return tuple(min(col) for col in zip(*vs))


class UF:
    def __init__(self, n):
        self.p = list(range(n))

    def f(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        a, b = self.f(a), self.f(b)
        if a != b:
            self.p[max(a, b)] = min(a, b)


def jac(a, b):
    return len(a & b) / max(1, len(a | b))


def main():
    filas = []
    with gzip.open(RAIZ / "data/temarios/temas.csv.gz", "rt", encoding="utf-8") as f:
        orden = Counter()
        for r in csv.DictReader(f):
            orden[r["temario"]] += 1
            filas.append((r["temario"], orden[r["temario"]], r["texto"], r["materia"], r["normas"]))
    # textos únicos por conjunto de palabras
    unico, de_fila = {}, []
    for t, i, tx, m, nn in filas:
        ws = palabras(tx)
        if len(ws) < 2:
            ws = frozenset(plano(tx).split()[:8]) or frozenset(["_vacio"])
        k = unico.setdefault(ws, len(unico))
        de_fila.append(k)
    conj = [None] * len(unico)
    for ws, k in unico.items():
        conj[k] = ws
    print(f"  temas {len(filas)}, conjuntos distintos {len(conj)}", file=sys.stderr)
    firmas = [minhash(ws) for ws in conj]
    print("  minhash hecho", file=sys.stderr)
    # vecinos candidatos (comparten alguna banda) con parecido real >= UMBRAL
    vecinos = defaultdict(set)
    pares = 0
    for b in range(BANDAS):
        cubo = defaultdict(list)
        for k, fm in enumerate(firmas):
            cubo[fm[b * FILAS:(b + 1) * FILAS]].append(k)
        for ks in cubo.values():
            if len(ks) < 2 or len(ks) > 60:
                continue  # cubos enormes = temas muy cortos y genéricos; se dejan solos
            for x in range(len(ks)):
                for y in range(x + 1, len(ks)):
                    a, c = ks[x], ks[y]
                    if c in vecinos[a]:
                        continue
                    pares += 1
                    if jac(conj[a], conj[c]) >= UMBRAL:
                        vecinos[a].add(c)
                        vecinos[c].add(a)
    print(f"  pares comparados {pares}", file=sys.stderr)
    # agrupación por líderes (sin encadenar): de la redacción más repetida a la menos, cada conjunto se une al
    # grupo de un vecino solo si se parece al LÍDER de ese grupo
    frec = Counter(de_fila)
    lider = {}
    grupo = [None] * len(conj)
    for k in sorted(range(len(conj)), key=lambda k: (-frec[k], len(conj[k]))):
        mejor, mj = None, UMBRAL
        for v in vecinos.get(k, ()):
            g = grupo[v]
            if g is None:
                continue
            j = jac(conj[k], conj[lider[g]])
            if j >= mj:
                mejor, mj = g, j
        if mejor is None:
            grupo[k] = k
            lider[k] = k
        else:
            grupo[k] = mejor
    # agrega por grupo
    textos = defaultdict(Counter)
    miembros = defaultdict(list)
    for fila, k in zip(filas, de_fila):
        g = grupo[k]
        textos[g][re.sub(r"^[\s\-–—•·*]+", "", fila[2]).strip()] += 1
        miembros[g].append(fila)
    G.mkdir(parents=True, exist_ok=True)
    ids = {}
    with gzip.open(G / "contenidos.csv.gz", "wt", encoding="utf-8", newline="") as fc, \
            gzip.open(G / "tema_contenido.csv.gz", "wt", encoding="utf-8", newline="") as ft:
        wc, wt = csv.writer(fc), csv.writer(ft)
        wc.writerow(["contenido", "titulo", "materia", "temas", "temarios", "convocatorias", "normas"])
        wt.writerow(["temario", "i", "contenido", "parecido"])
        for g, ms in sorted(miembros.items(), key=lambda x: -len({m[0] for m in x[1]})):
            titulo = min(textos[g].items(), key=lambda x: (-x[1], len(x[0])))[0]
            cid = "c" + hashlib.blake2b(titulo.encode(), digest_size=5).hexdigest()
            ids[g] = cid
            mat = Counter(m[3] for m in ms if m[3]).most_common(1)
            nn = Counter(n for m in ms for n in m[4].split("|") if n).most_common(5)
            temarios = {m[0] for m in ms}
            wc.writerow([cid, limpia(titulo[:400]), mat[0][0] if mat else "", len(ms), len(temarios),
                         len({t.split("#")[0] for t in temarios}), "|".join(n for n, _ in nn)])
            pt = palabras(titulo)
            for m in ms:
                wt.writerow([m[0], m[1], cid, round(jac(palabras(m[2]), pt), 2)])
    compartidos = sum(1 for ms in miembros.values() if len({m[0] for m in ms}) >= 2)
    res = {"temas": len(filas), "contenidos": len(miembros), "compartidos_por_2_o_mas_temarios": compartidos,
           "temas_en_contenido_compartido": sum(len(ms) for ms in miembros.values() if len({m[0] for m in ms}) >= 2)}
    (G / "contenidos_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
