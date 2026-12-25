#!/usr/bin/env python3
"""Compara los temarios de las oposiciones y calcula cuáles comparten temario.

Entrada: CACHE/temas.jsonl (scripts/temarios/boe.py), los temas de los anuncios de otros boletines
(CACHE_ANUNCIOS/*.jsonl, scripts/documentos/anuncios.py) y data/publicaciones/*.csv.
Salidas (data/temarios/):
- temarios.csv: una fila por temario (convocatoria y, si la convocatoria trae varios programas por especialidad, uno por
  especialidad): entidad, puesto, número de temas y reparto por materias.
- temas.csv.gz: una fila por tema, con su materia y las normas que cita.
- afinidad.csv: pares de temarios con temas en común (cuántos y qué parte de cada temario).
- grupos.csv: grupos de temarios afines (comparten al menos el UMBRAL de sus temas, por los dos lados).
- materias.csv: en cuántos temarios aparece cada materia común.
Uso: analizar.py CACHE DATA [CACHE_ANUNCIOS]
"""
import csv, gzip, hashlib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import norm, leer_csv, escribir_csv
from privacidad import limpia_obj
from web_datos import puesto
from temarios import externos

CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else None  # sin argumentos solo cuando lo importa externos.py
DATA = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data")
ANUNCIOS = Path(sys.argv[3]) if len(sys.argv) > 3 else None
OUT = DATA / "temarios"
UMBRAL = 0.6      # parte de los temas de cada temario que debe estar en el otro para considerarlos afines
MIN_PAR = 0.25    # parte mínima del temario menor para guardar el par en afinidad.csv
ESPECIALIDAD = re.compile(r"(?i)(especialidad|especializaci[oó]n|[áa]rea de|perfil|categor[ií]a|escala|cuerpo|plaza|puesto)")
VACIAS = set("el la los las de del y en a por con su sus al o u e lo para que se como sobre entre sin segun".split())


def clave_tema(t):
    """Dos temas son «el mismo tema» si citan la misma norma principal dentro de la misma materia o si su texto,
    sin numeración ni signos, es igual. La primera regla junta los temas «Ley 39/2015 (I)», «(II)»... en uno solo."""
    if t["normas"]:
        return f"{t['materia']}|{t['normas'][0]}"
    tx = re.sub(r"\((i|ii|iii|iv|v|vi|vii|viii|ix|x)\)", " ", norm(t["texto"]))
    pal = [w for w in tx.split() if w not in VACIAS][:18]
    return "t|" + hashlib.md5(" ".join(pal).encode()).hexdigest()[:12]


def partir(temas):
    """Separa los programas por especialidad cuando la convocatoria trae varios (bloques comunes + uno por especialidad)."""
    bloques = list(dict.fromkeys(t["bloque"] for t in temas))
    esp = [b for b in bloques if b and ESPECIALIDAD.search(b) and not re.search(r"(?i)comun|general", b)]
    if len(esp) < 2:
        anexos = list(dict.fromkeys(t.get("anexo", "") for t in temas))
        if len(anexos) >= 2:
            return [(a, [t for t in temas if t.get("anexo", "") == a]) for a in anexos]
        return [("", temas)]
    comunes = [t for t in temas if t["bloque"] not in esp]
    return [(b, comunes + [t for t in temas if t["bloque"] == b]) for b in esp]


def publicados(registros, pubs):
    """Temarios de data/temarios/ que esta caché no tiene (p. ej. leídos en otro ordenador): se conservan."""
    if not (OUT / "temarios.csv").exists() or not (OUT / "temas.csv.gz").exists():
        return []
    leidos = {i for i, r in registros.items() if not r.get("error")}
    out = {t["temario"]: {"uid": t["temario"], "conv": t["convocatoria"], "especialidad": t["especialidad"], "temas": [], "puesto": t["puesto"]}
           for t in leer_csv(OUT / "temarios.csv") if t["convocatoria"] in pubs and t["convocatoria"] not in leidos}
    with gzip.open(OUT / "temas.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for t in csv.DictReader(fh):
            if t["temario"] in out:
                out[t["temario"]]["temas"].append({**t, "normas": [x for x in t["normas"].split("|") if x]})
    return [u for u in out.values() if u["temas"]]


def main():
    pubs = {}
    for f in sorted(DATA.glob("publicaciones/*.csv")):
        for p in leer_csv(f):
            pubs[p["id"]] = p
    fichas = {r["uid"]: r for r in leer_csv(DATA / "fichas.csv")}
    # Catálogo de puestos (si está): puesto principal (orden 1) de cada convocatoria y su puesto genérico (padre)
    cat, asig = {}, {}
    if (DATA / "puestos" / "catalogo.csv").exists() and (DATA / "puestos" / "asignaciones.csv.gz").exists():
        cat = {r["id"]: r for r in leer_csv(DATA / "puestos" / "catalogo.csv")}
        with gzip.open(DATA / "puestos" / "asignaciones.csv.gz", "rt", encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                if r["orden"] == "1":
                    asig[r["id"]] = r["puesto_id"]
    unidades = []  # {uid, conv, especialidad, temas}
    registros = {}
    if (CACHE / "temas.jsonl").exists():
        for linea in (CACHE / "temas.jsonl").open(encoding="utf-8"):
            r = json.loads(linea)
            registros[r["id"]] = r
    if ANUNCIOS and ANUNCIOS.exists():
        for f in sorted(ANUNCIOS.glob("*.jsonl")):
            for linea in f.open(encoding="utf-8"):
                try:
                    r = json.loads(linea)
                except ValueError:
                    continue
                if r.get("temas"):
                    registros[r["id"]] = r
    registros.update(externos.cargar())  # referencia/temarios_externos.csv
    for r in registros.values():
        if not r.get("temas") or r["id"] not in pubs:
            continue
        for k, (esp, ts) in enumerate(partir(r["temas"])):
            if len(ts) >= 3:
                unidades.append({"uid": f"{r['id']}" + (f"#{k + 1}" if esp else ""), "conv": r["id"], "especialidad": esp, "temas": ts, "puesto": r.get("puesto", "")})
    conservados = publicados(registros, pubs)
    unidades += conservados
    print(f"Temarios conservados de la versión publicada: {len(conservados)}", file=sys.stderr)
    print(f"Temarios: {len(unidades)} (de {len({u['conv'] for u in unidades})} convocatorias)", file=sys.stderr)

    filas_t, filas_tm = [], []
    claves, mat_glob = [], Counter()
    for u in unidades:
        p = pubs[u["conv"]]
        ent = fichas.get(p["entidad_uid"], {})
        cs = [clave_tema(t) for t in u["temas"]]
        u["claves"] = set(cs)
        claves.append(u["claves"])
        mats = Counter(t["materia"] or "especifica" for t in u["temas"])
        for m in mats:
            mat_glob[m] += 1
        u["puesto"] = u["puesto"] or puesto(p["plazas"], p["titulo"]) or p["epigrafe"]
        filas_t.append({"temario": u["uid"], "convocatoria": u["conv"], "fecha": p["fecha"], "entidad_uid": p["entidad_uid"],
                        "entidad": p["entidad_nombre"], "ambito": ent.get("ambito", ""), "ccaa": ent.get("ccaa", ""),
                        "puesto": u["puesto"], "especialidad": u["especialidad"], "grupos": p["grupos"], "personal": p["personal"],
                        "n_temas": len(u["temas"]), "n_temas_distintos": len(u["claves"]),
                        "materias": "|".join(f"{m}:{n}" for m, n in mats.most_common()), "url": p["url_html"],
                        "puesto_id": asig.get(u["conv"], ""), "puesto_catalogo": cat.get(asig.get(u["conv"]), {}).get("nombre", ""),
                        "puesto_generico": cat.get(cat.get(asig.get(u["conv"]), {}).get("padre"), {}).get("nombre", "")})
        for t, c in zip(u["temas"], cs):
            filas_tm.append({"temario": u["uid"], "bloque": t["bloque"], "n": t["n"], "texto": t["texto"], "materia": t["materia"],
                             "normas": "|".join(t["normas"]), "clave": c})

    # Pares con temas en común: índice invertido de claves (las muy frecuentes no generan candidatos por sí solas)
    indice = defaultdict(list)
    for i, cs in enumerate(claves):
        for c in cs:
            indice[c].append(i)
    limite = max(50, len(unidades) // 4)
    comunes = Counter()
    for c, us in indice.items():
        if len(us) > limite or len(us) < 2:
            continue
        for a in range(len(us)):
            for b in range(a + 1, len(us)):
                comunes[(us[a], us[b])] += 1
    pares = []
    for (a, b), n in comunes.items():
        n = len(claves[a] & claves[b])
        ca, cb = n / len(claves[a]), n / len(claves[b])
        if min(ca, cb) < MIN_PAR and max(ca, cb) < 0.5:
            continue
        pares.append((a, b, n, ca, cb))
    print(f"Pares con temas en común: {len(pares)}", file=sys.stderr)

    # Grupos de temarios afines (unión-búsqueda sobre los pares que superan el umbral por los dos lados)
    padre = list(range(len(unidades)))

    def raiz(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x
    for a, b, n, ca, cb in pares:
        if min(ca, cb) >= UMBRAL:
            padre[raiz(a)] = raiz(b)
    grupos = defaultdict(list)
    for i in range(len(unidades)):
        grupos[raiz(i)].append(i)
    filas_g = []
    gid = {}
    for k, (r, miembros) in enumerate(sorted(((r, m) for r, m in grupos.items() if len(m) > 1), key=lambda x: -len(x[1]))):
        for i in miembros:
            gid[i] = k + 1
        nombres = Counter(norm(unidades[i]["puesto"])[:60] for i in miembros)
        ents = len({filas_t[i]["entidad_uid"] for i in miembros})
        nucleo = set.intersection(*(claves[i] for i in miembros))
        filas_g.append({"grupo": k + 1, "temarios": len(miembros), "entidades": ents,
                        "puesto_mas_frecuente": unidades[miembros[0]]["puesto"] if not nombres else next(unidades[i]["puesto"] for i in miembros if norm(unidades[i]["puesto"])[:60] == nombres.most_common(1)[0][0]),
                        "temas_comunes_a_todos": len(nucleo), "miembros": "|".join(unidades[i]["uid"] for i in miembros)})
    for i, f in enumerate(filas_t):
        f["grupo"] = gid.get(i, "")

    OUT.mkdir(parents=True, exist_ok=True)
    escribir_csv(OUT / "temarios.csv", filas_t, list(filas_t[0].keys()) if filas_t else ["temario"])
    with gzip.open(OUT / "temas.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["temario", "bloque", "n", "texto", "materia", "normas", "clave"])
        w.writeheader()
        w.writerows(map(limpia_obj, filas_tm))
    escribir_csv(OUT / "afinidad.csv", [{"temario_a": unidades[a]["uid"], "temario_b": unidades[b]["uid"], "temas_comunes": n,
                                         "parte_de_a": round(ca, 3), "parte_de_b": round(cb, 3)} for a, b, n, ca, cb in sorted(pares, key=lambda x: -min(x[3], x[4]))],
                 ["temario_a", "temario_b", "temas_comunes", "parte_de_a", "parte_de_b"])
    escribir_csv(OUT / "grupos.csv", filas_g, ["grupo", "temarios", "entidades", "puesto_mas_frecuente", "temas_comunes_a_todos", "miembros"])
    escribir_csv(OUT / "materias.csv", [{"materia": m, "temarios": n, "parte": round(n / max(1, len(unidades)), 3)} for m, n in mat_glob.most_common()],
                 ["materia", "temarios", "parte"])
    print(f"Grupos afines: {len(filas_g)}; temarios en algún grupo: {len(gid)}", file=sys.stderr)


if __name__ == "__main__":
    main()
