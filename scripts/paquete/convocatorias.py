#!/usr/bin/env python3
"""Convocatorias publicadas desde DESDE, en el formato que carga buscaopo.es (una línea JSON por convocatoria).

«i» es el id original (BOE-A-…, CIDO-…), estable de un día para otro. La web omite las que ya tiene, así que el
fichero puede repetir convocatorias de días anteriores: eso permite recuperar las que un boletín publica con retraso.
No salen las repetidas del BOE, la provisión de puestos, las copias de CIDO de convocatorias estatales ni la UIC.
Antes hay que ejecutar scripts/puestos.py y scripts/web_datos.py (con los mismos datos).
También escribe, junto a SALIDA, repetidas.jsonl: las copias de CIDO en catalán que sobran y el enlace del original del BOE,
para que la web retire la copia si ya la tenía ({"u": copia, "por": [originales]}). «sustituye»: copias a las que reemplaza una nueva.
Y castellano.jsonl: título y enlace en castellano de lo que CIDO trae en catalán pero también existe en castellano (castellano.py),
para cambiarlos en las fichas que la web ya tiene ({"u": copia, "titulo", "url", "et": texto del enlace}). Las nuevas salen ya así.
DOGC=1: también las que citan el DOGC, que tiene edición en castellano. SIN_CASTELLANO=1: no traduce nada.
Uso: convocatorias.py DATA DESDE(AAAA-MM-DD) SALIDA.jsonl [NODOS.tsv]   (NODOS: enlaces que ya están en la web)
"""
import array, base64, csv, datetime as dt, glob, json, os, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import castellano

DATA, DESDE, SALIDA = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
NODOS = sys.argv[4] if len(sys.argv) > 4 else None
HOY = dt.date.today().isoformat()  # algunas webs dan como fecha la del cierre del plazo
PRIVADA = re.compile(r"Universitat Internacional de Catalunya")  # no es empleo público; web_datos.py también la quita
WEB = DATA.resolve().parent / "web" / "datos"


def corta(u):
    return re.sub(r"^(https?://)?(www\.)?", "", (u or "").strip(), flags=re.I).rstrip("/")


M = json.loads((WEB / "meta.json").read_text(encoding="utf-8"))
E = json.loads((WEB / "entidades.json").read_text(encoding="utf-8"))
crudo = base64.b64decode((WEB / "pub.b64.txt").read_bytes())
C = {}
for k, t, off in M["bin"]:
    a = array.array("H" if t == "u16" else "B")
    a.frombytes(crudo[off:off + M["n"] * a.itemsize])
    if sys.byteorder != "little":
        a.byteswap()
    C[k] = a
textos = []
for f in sorted((WEB / "textos").glob("*.json"), key=lambda f: int(f.stem)):
    textos += json.loads(f.read_text(encoding="utf-8"))
pubs = []
for f in sorted(glob.glob(str(DATA / "publicaciones" / "*.csv"))):
    with open(f, newline="", encoding="utf-8") as fh:
        pubs += [r for r in csv.DictReader(fh) if r["fecha"] >= "2021-01-01" and not (
            r["boletin"] == "cido" and PRIVADA.search(r["organo_texto"] + " " + r["departamento"] + " " + r["titulo"]))]
pubs.sort(key=lambda r: (r["fecha"], r["boletin"], r["id"]))  # mismo orden que web_datos.py
assert len(pubs) == len(textos) == M["n"]
hay = {corta(l.split("\t")[0]) for l in open(NODOS, encoding="utf-8") if l.startswith("http")} if NODOS else set()
D, n, vistas = M["dic"], Counter(), set()
boe_por = {}   # (entidad, fecha) -> enlaces de sus convocatorias del BOE que no están repetidas
for j, p in enumerate(pubs):
    if p["boletin"] == "boe" and p["tipo_acto"] == "convocatoria" and p["fecha"] >= DESDE and p["entidad_uid"] and not C["dup"][j]:
        boe_por.setdefault((p["entidad_uid"], p["fecha"]), []).append((j, corta(p["url_html"] or p["url_pdf"])))
sustituye, repetidas = {}, []
for j, p in enumerate(pubs):
    # sin límite de fecha: CIDO suele publicar semanas antes que el extracto del BOE
    if p["boletin"] == "cido" and p["tipo_acto"] == "convocatoria" and C["dup"][j]:
        dias = {c.split(":")[2] for c in p["boletines_citados"].split("|") if c.startswith("boe:") and c.count(":") > 1}
        amplia = C["ent"][j] == 65535 or M["dic"]["ambito"][E[C["ent"][j]][3]] not in ("local", "universidades")
        por = sorted({u for d in dias for k, u in boe_por.get((p["entidad_uid"], d), ()) if not amplia or C["plazas"][k] == C["plazas"][j] != 65535})
        if por:
            u = corta(p["url_html"] or p["url_pdf"])
            repetidas.append({"u": u, "por": por})
            for x in por:
                sustituye.setdefault(x, []).append(u)
(Path(SALIDA).parent / "repetidas.jsonl").write_text("".join(json.dumps(r) + "\n" for r in repetidas), encoding="utf-8")
n["copias_de_cido"] = len(repetidas)
# Lo de CIDO que también está en castellano: título y enlace nuevos, por posición en pubs
cast, solo_cido = {}, set()
saldran = {corta(p["url_html"] or p["url_pdf"]) for p in pubs if p["boletin"] == "boe" and p["proceso"] != "provision_puestos"}
copias = {r["u"] for r in repetidas if saldran & set(r["por"])}  # las de concursos de traslado no: su original no se carga
if not os.environ.get("SIN_CASTELLANO"):
    cido = [(j, p) for j, p in enumerate(pubs) if p["boletin"] == "cido" and p["fecha"] >= DESDE and p["tipo_acto"] == "convocatoria"]
    castellano.precarga(c[2] for _, p in cido for c in castellano.citas(p, "boe") if c[2])
    for j, p in cido:
        ambito = M["dic"]["ambito"][E[C["ent"][j]][3]] if C["ent"][j] != 65535 else ""
        d = castellano.destino(p, castellano.es_estatal(p["entidad_nombre"], ambito), dogc=os.environ.get("DOGC") == "1")
        if d and corta(p["url_html"]) not in copias:  # las copias se retiran: no hace falta traducirlas
            cast[j] = d
            # Adif, Enaire… anuncian en la sección V del BOE, que no recogemos: su convocatoria solo nos llega por CIDO.
            # Las de los ministerios no: son las de la oferta general, con su original del BOE en otra fecha.
            dias = {c[2] for c in castellano.citas(p, "boe")}
            if ambito == "estatal" and dias and not p["entidad_nombre"].startswith("Ministerio") and not any((p["entidad_uid"], x) in boe_por for x in dias):
                solo_cido.add(j)
    orden = sorted(cast)
    for j, t in zip(orden, castellano.traduce([textos[j][0] for j in orden])):
        cast[j] = (t, *cast[j])
        if castellano.RESTOS.search(t):
            n["titulo_dudoso"] += 1; print("Título dudoso:", t, file=sys.stderr)
with open(Path(SALIDA).parent / "castellano.jsonl", "w", encoding="utf-8") as out:
    for j, (t, u, et) in sorted(cast.items()):
        out.write(json.dumps({"u": corta(pubs[j]["url_html"]), "titulo": t, "url": u, "et": et}, ensure_ascii=False) + "\n")
n["en_castellano"] = len(cast)
with open(SALIDA, "w", encoding="utf-8") as out:
    for j, p in enumerate(pubs):
        if p["fecha"] < DESDE or p["tipo_acto"] != "convocatoria":
            continue
        u = corta(p["url_html"] or p["url_pdf"])
        assert corta(textos[j][1]) == u, p["id"]
        v = lambda k: D[k][C[k][j]]
        if not u: n["sin_enlace"] += 1; continue
        if u in hay: n["ya_en_la_web"] += 1; continue
        if C["dup"][j] and j not in solo_cido: n["duplicada_boe"] += 1; continue
        if p["proceso"] == "provision_puestos" or v("proceso") == "provision_puestos": n["provision"] += 1; continue
        if u in vistas: n["url_repetida"] += 1; continue
        e, c = C["ent"][j], C["catpuesto"][j]
        # CIDO repite convocatorias estatales del BOE.
        # Las estatales que no citan el BOE (Ineco, Tragsa, BSC, ADIF...) solo están en CIDO: no se excluyen.
        if p["boletin"] == "cido" and e != 65535 and j not in solo_cido \
                and M["dic"]["ambito"][E[e][3]] == "estatal" and "boe:" in p["boletines_citados"]:
            n["cido_estatal"] += 1; continue
        vistas.add(u)
        out.write(json.dumps({
            "i": p["id"], "fecha": min(p["fecha"], HOY), "ent": E[e][0] if e != 65535 else "", "acto": "convocatoria",
            "proceso": v("proceso"), "plazas": C["plazas"][j], "puesto": M["puestos"][C["puesto"][j]],
            "cat": M["catalogo"][c - 1][0] if c else "", "familia": v("familia"), "sistema": v("sistema"), "turno": v("turno"),
            "personal": v("personal"), "grupos": v("grupos"), "boletin": v("boletin"), "duracion": v("duracion"),
            "estab": C["estab"][j], "titulo": cast[j][0] if j in cast else textos[j][0],
            "url": cast[j][1] if j in cast else textos[j][1], **({"et": cast[j][2]} if j in cast else {}),
            **({"sustituye": sustituye[u]} if u in sustituye else {})}, ensure_ascii=False) + "\n")
        n["nuevas"] += 1
        n["nuevas:" + p["boletin"]] += 1
print(dict(n), file=sys.stderr)
