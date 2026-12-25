#!/usr/bin/env python3
"""Temarios que no salen de ningún boletín: están en las bases que la entidad cuelga en su web (p. ej. Adif).

Entrada: referencia/temarios_externos.csv (convocatoria, puesto, bloque, n, texto, normas, fuente). `normas` es opcional: norma
que regula el tema cuando el texto no la cita por su número (RCF → real decreto 664/2015). Añadir un temario es añadir
filas; `convocatoria` es el id de la publicación en data/publicaciones/.

`analizar.py` los incorpora al rehacerlo todo desde la caché. Este script los incorpora sin la caché: sustituye o añade
solo esas convocatorias en data/temarios/ y calcula su afinidad con el resto, con las mismas reglas. Se puede repetir.
Uso: externos.py
"""
import csv, gzip, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import RAIZ, norm, leer_csv, escribir_csv
from temarios.temas import materia, normas

FICH = RAIZ / "referencia" / "temarios_externos.csv"


def cargar():
    """{convocatoria: registro} con la misma forma que las líneas de la caché de scripts/temarios/boe.py."""
    out = {}
    if not FICH.exists():
        return out
    for r in leer_csv(FICH):
        tn = norm(r["texto"])
        ns = [x for x in r["normas"].split("|") if x]
        out.setdefault(r["convocatoria"], {"id": r["convocatoria"], "puesto": r["puesto"], "temas": []})["temas"].append(
            {"bloque": r["bloque"], "n": int(r["n"]), "texto": r["texto"], "materia": materia(tn),
             "normas": ns + [x for x in normas(tn) if x not in ns]})
    return out


def main():
    from temarios.analizar import clave_tema, UMBRAL, MIN_PAR
    from web_datos import puesto
    csv.field_size_limit(10**8)
    out = RAIZ / "data" / "temarios"
    ext = cargar()
    pubs = {p["id"]: p for f in sorted((RAIZ / "data" / "publicaciones").glob("*.csv")) for p in leer_csv(f) if p["id"] in ext}
    for i in sorted(set(ext) - set(pubs)):
        print(f"Sin publicación, se omite: {i}", file=sys.stderr)
    fichas = {r["uid"]: r for r in leer_csv(RAIZ / "data" / "fichas.csv")}
    ts = [t for t in leer_csv(out / "temarios.csv") if t["convocatoria"] not in ext]
    campos = list(leer_csv(out / "temarios.csv")[0])
    with gzip.open(out / "temas.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        temas = [t for t in csv.DictReader(fh) if t["temario"].split("#")[0] not in ext]
    claves = defaultdict(set)
    for t in temas:
        claves[t["temario"]].add(t["clave"])
    nuevos = []
    for i, p in pubs.items():
        tt = ext[i]["temas"]
        cs = [clave_tema(t) for t in tt]
        claves[i] = set(cs)
        nuevos.append(i)
        m = Counter(t["materia"] or "especifica" for t in tt)
        f = fichas.get(p["entidad_uid"], {})
        ts.append({"temario": i, "convocatoria": i, "fecha": p["fecha"], "entidad_uid": p["entidad_uid"],
                   "entidad": p["entidad_nombre"], "ambito": f.get("ambito", ""), "ccaa": f.get("ccaa", ""),
                   "puesto": ext[i]["puesto"] or puesto(p["plazas"], p["titulo"]) or p["epigrafe"], "especialidad": "", "grupos": p["grupos"],
                   "personal": p["personal"], "n_temas": len(tt), "n_temas_distintos": len(claves[i]),
                   "materias": "|".join(f"{k}:{n}" for k, n in m.most_common()), "url": p["url_html"]})
        temas += [{"temario": i, "bloque": t["bloque"], "n": t["n"], "texto": t["texto"], "materia": t["materia"],
                   "normas": "|".join(t["normas"]), "clave": c} for t, c in zip(tt, cs)]

    # afinidad de los nuevos con todos (y entre ellos)
    af = [r for r in leer_csv(out / "afinidad.csv") if r["temario_a"] not in ext and r["temario_b"] not in ext]
    indice = defaultdict(set)
    for u, cs in claves.items():
        for c in cs:
            indice[c].add(u)
    limite = max(50, len(claves) // 4)
    grupo = {t["temario"]: t.get("grupo") or "" for t in ts}
    enlaces = []
    for k, a in enumerate(nuevos):
        cand = {b for c in claves[a] if 2 <= len(indice[c]) <= limite for b in indice[c]} - {a} - set(nuevos[:k])
        for b in sorted(cand):
            n = len(claves[a] & claves[b])
            pa, pb = n / len(claves[a]), n / len(claves[b])
            if min(pa, pb) < MIN_PAR and max(pa, pb) < 0.5:
                continue
            af.append({"temario_a": a, "temario_b": b, "temas_comunes": n, "parte_de_a": round(pa, 3), "parte_de_b": round(pb, 3)})
            if min(pa, pb) >= UMBRAL:
                enlaces.append((a, b))
    af.sort(key=lambda r: -min(float(r["parte_de_a"]), float(r["parte_de_b"])))

    # grupos: los nuevos se unen al grupo del temario afín o forman uno nuevo; los números que ya existen no cambian
    gs = leer_csv(out / "grupos.csv")
    for g in gs:
        g["miembros"] = "|".join(m for m in g["miembros"].split("|") if m.split("#")[0] not in ext)
    gs = [g for g in gs if len(g["miembros"].split("|")) > 1]
    por_t = {t["temario"]: t for t in ts}
    sig = max([int(g["grupo"]) for g in gs] or [0]) + 1
    for a, b in enlaces:
        ga, gb = grupo[a], grupo[b]
        if ga and gb and ga != gb:
            continue  # no se fusionan grupos aquí: lo hace analizar.py al rehacerlo todo
        g = ga or gb
        if not g:
            g, sig = str(sig), sig + 1
        grupo[a] = grupo[b] = g
    miembros = defaultdict(list)
    for u, g in grupo.items():
        if g:
            miembros[str(g)].append(u)
    viejos = {g["grupo"]: g for g in gs}
    for g, ms in miembros.items():
        if not any(m in ext for m in ms):
            continue
        f = viejos.get(g) or {"grupo": g, "puesto_mas_frecuente": Counter(por_t[m]["puesto"] for m in ms).most_common(1)[0][0]}
        f.update(temarios=len(ms), entidades=len({por_t[m]["entidad_uid"] for m in ms}),
                 temas_comunes_a_todos=len(set.intersection(*(claves[m] for m in ms))), miembros="|".join(ms))
        if g not in viejos:
            gs.append(f)
    for t in ts:
        t["grupo"] = grupo[t["temario"]]
    mats = Counter(x.split(":")[0] for t in ts for x in t["materias"].split("|") if x)

    escribir_csv(out / "temarios.csv", [{c: t.get(c, "") for c in campos} for t in ts], campos)
    with gzip.open(out / "temas.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["temario", "bloque", "n", "texto", "materia", "normas", "clave"])
        w.writeheader()
        w.writerows(temas)
    escribir_csv(out / "afinidad.csv", af, ["temario_a", "temario_b", "temas_comunes", "parte_de_a", "parte_de_b"])
    escribir_csv(out / "grupos.csv", gs, ["grupo", "temarios", "entidades", "puesto_mas_frecuente", "temas_comunes_a_todos", "miembros"])
    escribir_csv(out / "materias.csv", [{"materia": m, "temarios": n, "parte": round(n / len(ts), 3)} for m, n in mats.most_common()],
                 ["materia", "temarios", "parte"])
    print(f"Temarios externos: {len(nuevos)} convocatorias, {sum(len(ext[i]['temas']) for i in nuevos)} temas; total {len(ts)} temarios", file=sys.stderr)


if __name__ == "__main__":
    main()
