#!/usr/bin/env python3
"""Exporta plazos, cronología y fechas de examen para el módulo buscaopo_calendario de buscaopo.es.

Una línea JSON por dato. «u» es la URL del anuncio de la convocatoria sin «https://» ni «www.» (la misma clave que
field_enlace_oficial de los nodos «publicacion»):
  {"k": "plazo", "u", "ini", "fin"}                                       plazo de solicitud estimado (solo BOE)
  {"k": "hito", "u", "f", "acto", "bol", "titulo", "url", "prob"}         publicación posterior del mismo proceso
  {"k": "examen", "u", "f", "hora", "ej", "ctx", "url", "titulo", "org"}  fecha de examen anunciada en el BOE
Los hitos siguen las reglas de web_datos.cronologia(): los que el BOE enlaza a la convocatoria (prob = 0) y, en
entidades locales, los de la misma entidad y la misma denominación del puesto hasta la siguiente convocatoria (prob = 1).
Uso: fechas.py CACHE_DOCS DATA DESDE(AAAA-MM-DD) SALIDA.jsonl
"""
import csv, datetime as dt, glob, json, re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fechas.plazos import plazo
from web_datos import ACTOS_SEGUIMIENTO, ANUNCIA_EXAMEN, MESES_N, puesto, sin_acentos

CACHE, DATA, DESDE, SALIDA = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
MES = re.compile(r"de (\d{1,2}) de (" + "|".join(MESES_N) + r")(?: de (\d{4}))?")
csv.field_size_limit(10**8)


def corta(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").rstrip("/")


def boe(i):
    return f"https://www.boe.es/diario_boe/txt.php?id={i}"


def main():
    with open(DATA / "fichas.csv", newline="", encoding="utf-8") as fh:
        fichas = {r["uid"]: r for r in csv.DictReader(fh)}
    pubs = {}
    for a in range(int(DESDE[:4]), dt.date.today().year + 1):
        for f in sorted(glob.glob(str(DATA / "publicaciones" / f"*-{a}.csv"))):
            with open(f, newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    if r["fecha"] >= DESDE:
                        r["url"] = r["url_html"] or r["url_pdf"]
                        pubs[r["id"]] = r
    convs = {i: r for i, r in pubs.items() if r["tipo_acto"] == "convocatoria"}
    out, n = [], defaultdict(int)

    def add(**x):
        out.append(x); n[x["k"]] += 1

    for r in convs.values():
        p = plazo(r["fecha"], r["plazo"]) if r["plazo"] else None
        if p:
            add(k="plazo", u=corta(r["url"]), ini=p[0], fin=p[1])

    def hito(c, r, prob):
        tit = r["titulo"] or r["plazas"]
        acto = "anuncio_examen" if ANUNCIA_EXAMEN.search(sin_acentos(tit)) else r["tipo_acto"]
        add(k="hito", u=corta(c["url"]), f=r["fecha"], acto=acto, bol=r["boletin"], titulo=tit[:400], url=r["url"], prob=prob)

    # 1) disposiciones posteriores que enlaza el propio BOE
    vistos = defaultdict(set)
    for f in sorted(glob.glob(str(CACHE / "boe" / "*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            c = convs.get(r.get("id"))
            if not c:
                continue
            for ref, pal, txt in r.get("posteriores") or []:
                if ref in vistos[c["id"]]:
                    continue
                if ref in pubs:
                    if pubs[ref]["fecha"] >= c["fecha"]:
                        vistos[c["id"]].add(ref); hito(c, pubs[ref], 0)
                    continue
                m = MES.search(txt)
                if not m:
                    continue
                try:
                    d = dt.date(int(m.group(3) or ref.split("-")[2]), MESES_N[m.group(2)], int(m.group(1))).isoformat()
                except ValueError:
                    continue
                if d >= c["fecha"]:
                    vistos[c["id"]].add(ref)
                    add(k="hito", u=corta(c["url"]), f=d, acto="posterior", bol="boe", titulo=(pal + " " + txt)[:400], url=boe(ref), prob=0)

    # 2) entidades locales: misma entidad y mismo puesto, hasta la siguiente convocatoria (máx. 540 días)
    grupos = defaultdict(list)
    for r in pubs.values():
        pu = puesto(r["plazas"], r["titulo"])
        if pu and fichas.get(r["entidad_uid"], {}).get("ambito") == "local":
            grupos[(r["entidad_uid"], pu)].append(r)
    for rs in grupos.values():
        rs.sort(key=lambda r: (r["fecha"], r["boletin"], r["id"]))
        cs = [r for r in rs if r["tipo_acto"] == "convocatoria"]
        for a, c in enumerate(cs):
            fin = dt.date.fromisoformat(c["fecha"]) + dt.timedelta(days=540)
            if a + 1 < len(cs):
                fin = min(fin, dt.date.fromisoformat(cs[a + 1]["fecha"]) - dt.timedelta(days=1))
            for r in rs:
                if r["tipo_acto"] in ACTOS_SEGUIMIENTO and c["fecha"] <= r["fecha"] <= fin.isoformat() and r["id"] not in vistos[c["id"]]:
                    vistos[c["id"]].add(r["id"]); hito(c, r, 1)

    # 3) fechas de examen: una por anuncio y día
    juntas = {}
    with open(DATA / "fechas" / "examenes.csv", newline="", encoding="utf-8") as fh:
        for x in csv.DictReader(fh):
            if x["fecha_examen"] >= DESDE:
                juntas.setdefault((x["anuncio"], x["fecha_examen"]), []).append(x)
    for (an, f), xs in sorted(juntas.items(), key=lambda t: (t[0][1], t[0][0])):
        ejs = list(dict.fromkeys(x["ejercicio"] for x in xs))
        if len(ejs) > 1 and "Ejercicio" in ejs:
            ejs.remove("Ejercicio")
        c, a = pubs.get(xs[0]["convocatoria"]), pubs.get(an)
        r = c or a
        add(k="examen", u=corta(c["url"]) if c else corta(boe(xs[0]["convocatoria"])) if xs[0]["convocatoria"] else "", f=f,
            hora=min((x["hora"] for x in xs if x["hora"]), default="") if len({x["hora"] for x in xs if x["hora"]}) == 1 else "",
            ej=" y ".join([ejs[0]] + [e[0].lower() + e[1:] for e in ejs[1:]])[:120], ctx=xs[0]["contexto"][:240], url=boe(an),
            titulo=(r["titulo"] if r else xs[0]["titulo_anuncio"])[:400], org=(r["entidad_nombre"] or r["departamento"])[:250] if r else "")

    with open(SALIDA, "w", encoding="utf-8") as fh:
        for x in out:
            fh.write(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{SALIDA}: " + ", ".join(f"{v} {k}" for k, v in n.items()), file=sys.stderr)


if __name__ == "__main__":
    main()
