#!/usr/bin/env python3
"""Construye la ficha de cada entidad, sus canales de publicación y el informe de cobertura.

Entradas: data/empleadores.csv, data/territorio.csv, data/publicaciones/*.csv, CACHE/wikidata/*.json, referencia/*.csv
Salidas: data/fichas.csv, data/canales.csv, data/boletines.csv, data/cobertura.csv
Uso: fichas.py CACHE DATA
"""
import csv, glob, html, json, re, shutil, sys, urllib.parse
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import leer_csv, escribir_csv, RAIZ, variantes_lugar

CACHE, DATA = Path(sys.argv[1]) / "wikidata", Path(sys.argv[2])
ent = {e["uid"]: e for e in leer_csv(DATA / "empleadores.csv")}
terr = {t["codigo_ine"] + t["nivel"]: t["nombre"] for t in leer_csv(DATA / "territorio.csv")}
FUN = {r["tipo"]: r["funciones"] for r in leer_csv(RAIZ / "referencia" / "funciones.csv")}
BOL = leer_csv(RAIZ / "referencia" / "boletines.csv")
bol = {b["id"]: b for b in BOL}
bol_ccaa = {b["ccaa"]: b["id"] for b in BOL if b["nivel"].startswith("autonomico")}
bol_prov = {}
for b in BOL:
    for p in b["provincias"].split("|"):
        if p:
            bol_prov[p] = b["id"]


def lugar_legible(n):
    m = re.match(r"^(.*),\s*(\S+)$", n or "")
    return f"{m.group(2)} {m.group(1)}" if m and len(m.group(2)) <= 3 else (n or "")


def texto_plano(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


# ---------- Wikidata ----------
wd = json.loads((CACHE / "wikidata.json").read_text()) if (CACHE / "wikidata.json").exists() else {}
wp = json.loads((CACHE / "wikipedia.json").read_text()) if (CACHE / "wikipedia.json").exists() else {}
cm = json.loads((CACHE / "commons.json").read_text()) if (CACHE / "commons.json").exists() else {}
ayto_de_mun = defaultdict(list)
for u, e in ent.items():
    if e["tipo"] == "ayuntamiento" and e["municipio_ine"]:
        ayto_de_mun[e["municipio_ine"]].append(u)
nombre_a_uid = defaultdict(list)
for u, e in ent.items():
    if e["ambito"] != "local":
        nombre_a_uid[e["nombre"]].append(u)

info = {}  # uid -> dict
def agrega(uid, r, fuente):
    if uid not in ent:
        return
    d = info.setdefault(uid, {"fuente": fuente, "item": r["i"], "logos": set(), "escudos": set(), "webs": set(), "art": "", "desc": ""})
    if d["item"] != r["i"]:  # otro elemento (p. ej. el municipio): solo completa lo que falte
        for k, kk in (("logo", "logos"), ("escudo", "escudos"), ("web", "webs")):
            if r.get(k) and not d[kk]:
                d[kk].add(r[k])
        d["art"] = d["art"] or r.get("art", "")
        return
    for k, kk in (("logo", "logos"), ("escudo", "escudos"), ("web", "webs")):
        if r.get(k):
            d[kk].add(r[k])
    d["art"] = d["art"] or r.get("art", "")
    d["desc"] = d["desc"] or r.get("desc", "")

for r in wd.get("dir3", []):
    agrega("es-dir3-" + r["clave"], r, "wikidata_dir3")
for r in wd.get("ine", []):
    c = r["clave"]
    if len(c) == 5 or (len(c) == 11 and c.endswith("000000")):
        for u in ayto_de_mun.get(c[:5], []):
            agrega(u, r, "wikidata_ine")
items_por_nombre = defaultdict(set)
for r in wd.get("nombre", []):
    items_por_nombre[r["clave"]].add(r["i"])
for r in wd.get("nombre", []):
    if len(items_por_nombre[r["clave"]]) == 1:
        for u in nombre_a_uid.get(r["clave"], []):
            agrega(u, r, "wikidata_nombre")


def fichero_commons(url):
    return urllib.parse.unquote(url.rsplit("/", 1)[1]) if url else ""


# ---------- Publicaciones observadas ----------
n_boe, fechas, citas = Counter(), defaultdict(list), defaultdict(Counter)
for f in sorted(glob.glob(str(DATA / "publicaciones" / "boe-*.csv"))):
    for p in leer_csv(f):
        u = p["entidad_uid"]
        if not u:
            continue
        n_boe[u] += 1
        fechas[u].append(p["fecha"])
        for c in filter(None, p["boletines_citados"].split("|")):
            citas[u][c.split(":")[0]] += 1

# ---------- Fichas ----------
CORREO_GENERICO = re.compile(r"@(gmail|hotmail|yahoo|outlook|telefonica|terra|ya|wanadoo|movistar|live|msn|icloud)\.|@(ayto\.alava\.net|dipalme\.org)$", re.I)
dominios = Counter(e["contacto"].split("@", 1)[1].strip().lower() for e in ent.values() if "@" in (e["contacto"] or ""))
fichas, canales = [], []
for u, e in ent.items():
    d = info.get(u, {})
    padre = ent.get(e["padre_uid"], {}).get("nombre", "") or "su administración de adscripción"
    if e["tipo"] == "ayuntamiento":
        lugar = lugar_legible(terr.get(e["municipio_ine"] + "municipio", "")) or re.sub(r"^Ayuntamiento de ", "", e["nombre"])
    elif e["tipo"] == "diputacion":
        lugar = terr.get(e["provincia"] + "provincia", "")
    else:
        lugar = lugar_legible(terr.get(e["ccaa"] + "ccaa", ""))
    funciones = FUN.get(e["tipo"], "").format(lugar=lugar, padre=padre)
    art = d.get("art", "")
    titulo_art = urllib.parse.unquote(art.rsplit("/wiki/", 1)[1]).replace("_", " ") if art else ""
    resumen = wp.get(titulo_art, "")
    logo, logo_tipo = "", ""
    if d.get("logos"):
        logo, logo_tipo = sorted(d["logos"])[0], "logo"
    elif d.get("escudos"):
        logo, logo_tipo = sorted(d["escudos"])[0], "escudo_municipio" if e["tipo"] == "ayuntamiento" else "escudo"
    lic = cm.get(fichero_commons(logo), {}) if logo else {}
    web, web_fuente = "", ""
    if d.get("webs"):
        web, web_fuente = sorted(d["webs"], key=len)[0], "wikidata"
    elif e["contacto"] and "@" in e["contacto"] and not CORREO_GENERICO.search(e["contacto"]) \
            and dominios[e["contacto"].split("@", 1)[1].strip().lower()] <= 3:  # dominios compartidos = proveedor de correo
        web, web_fuente = "https://www." + e["contacto"].split("@", 1)[1].strip().lower().removeprefix("www."), "dominio_correo_dir3"
    fe = sorted(fechas.get(u, []))
    fichas.append({
        "uid": u, "nombre": e["nombre"], "tipo": e["tipo"], "ambito": e["ambito"], "ccaa": e["ccaa"], "provincia": e["provincia"],
        "municipio_ine": e["municipio_ine"], "padre_uid": e["padre_uid"], "nif": e["nif"],
        "funciones": funciones, "funciones_fuente": "plantilla por tipo de entidad (referencia/funciones.csv)",
        "descripcion_wikidata": d.get("desc", ""),
        "resumen": resumen, "resumen_fuente": art, "resumen_licencia": "CC BY-SA 4.0" if resumen else "",
        "wikidata": d.get("item", "").rsplit("/", 1)[-1], "wikidata_cruce": d.get("fuente", ""),
        "web": web, "web_fuente": web_fuente,
        "logo_url": lic.get("url") or logo, "logo_tipo": logo_tipo, "logo_pagina": lic.get("pagina", ""),
        "logo_licencia": lic.get("licencia", ""), "logo_licencia_url": lic.get("licencia_url", ""),
        "logo_autor": texto_plano(lic.get("autor", ""))[:200],
        "n_publicaciones_boe": n_boe.get(u, 0), "primera_publicacion_boe": fe[0] if fe else "", "ultima_publicacion_boe": fe[-1] if fe else "",
    })

    # ---------- Canales ----------
    regla = []  # (boletin, motivo)
    t, a = e["tipo"], e["ambito"]
    instrumental = t in ("sociedad_mercantil", "fundacion", "entidad_publica_empresarial", "autoridad_portuaria", "mutua_colaboradora_ss", "otra_institucion_sin_lucro")
    if t == "comunidad_regantes":
        pass
    elif instrumental:
        pass  # sin obligación de boletín: web propia (DA 1.ª EBEP)
    elif a in ("estatal", "otras_instituciones"):
        regla.append(("boe", "convocatorias de la AGE y órganos constitucionales: BOE (art. 55 TREBEP, RD 364/1995)"))
    elif a == "universidades":
        regla += [("boe", "concursos de cuerpos docentes y convocatorias de PTGAS: BOE (LOSU)"),
                  (bol_ccaa.get(e["ccaa"]), "y diario oficial de su comunidad autónoma")]
    elif a == "autonomico":
        regla.append((bol_ccaa.get(e["ccaa"]), "convocatorias autonómicas: diario oficial de la comunidad"))
    elif a == "local":
        regla += [(bol_prov.get(e["provincia"]), "bases íntegras: boletín oficial de la provincia (art. 6 RD 896/1991)"),
                  (bol_ccaa.get(e["ccaa"]), "extracto: diario oficial de la comunidad autónoma (art. 6 RD 896/1991)"),
                  ("boe", "anuncio de la convocatoria: BOE (art. 6 RD 896/1991; abre el plazo de solicitudes)")]
    vistos = {}
    for b, motivo in regla:
        if b and b not in vistos:
            vistos[b] = motivo
    obs = Counter(citas.get(u, {}))
    if n_boe.get(u):
        obs["boe"] += n_boe[u]
    for b in sorted(set(vistos) | set(obs)):
        canales.append({"uid": u, "canal": b, "tipo_canal": "boletin", "nombre": bol.get(b, {}).get("nombre", b), "url": bol.get(b, {}).get("url", ""),
                        "base": "norma+observado" if b in vistos and obs.get(b) else ("norma" if b in vistos else "observado"),
                        "motivo": vistos.get(b, "citado en publicaciones del BOE"), "n_observadas": obs.get(b, 0)})
    if web:
        canales.append({"uid": u, "canal": "web", "tipo_canal": "web", "nombre": "Web / sede electrónica", "url": web,
                        "base": web_fuente, "motivo": "tablón y sección de empleo de la propia entidad" + (" (canal principal para el sector público instrumental, DA 1.ª TREBEP)" if instrumental else ""), "n_observadas": 0})

escribir_csv(DATA / "fichas.csv", fichas, list(fichas[0]))
escribir_csv(DATA / "canales.csv", canales, ["uid", "canal", "tipo_canal", "nombre", "url", "base", "motivo", "n_observadas"])
shutil.copy(RAIZ / "referencia" / "boletines.csv", DATA / "boletines.csv")

# ---------- Cobertura ----------
cob = defaultdict(Counter)
for f in fichas:
    k = (f["ambito"], f["tipo"])
    c = cob[k]
    c["entidades"] += 1
    c["con_wikidata"] += bool(f["wikidata"])
    c["con_logo"] += bool(f["logo_url"])
    c["con_resumen_wikipedia"] += bool(f["resumen"])
    c["con_web"] += bool(f["web"])
    c["con_publicaciones_boe"] += f["n_publicaciones_boe"] > 0
    c["publicaciones_boe"] += f["n_publicaciones_boe"]
cols = ["entidades", "con_wikidata", "con_logo", "con_resumen_wikipedia", "con_web", "con_publicaciones_boe", "publicaciones_boe"]
filas = [{"ambito": a, "tipo": t, **{c: v[c] for c in cols}} for (a, t), v in sorted(cob.items(), key=lambda kv: -kv[1]["entidades"])]
tot = Counter()
for v in cob.values():
    tot.update(v)
filas.append({"ambito": "TOTAL", "tipo": "", **{c: tot[c] for c in cols}})
escribir_csv(DATA / "cobertura.csv", filas, ["ambito", "tipo"] + cols)
print("Cobertura:", {c: tot[c] for c in cols}, file=sys.stderr)
