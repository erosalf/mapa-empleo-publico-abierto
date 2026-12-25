#!/usr/bin/env python3
"""Descarga de Wikidata, Wikipedia (es) y Wikimedia Commons los datos de ficha de cada entidad.

- Wikidata (CC0): elementos con código DIR3 (P6222) y municipios con código INE (P772); para el resto, búsqueda
  por nombre exacto en español entre elementos de España. Logo (P154), escudo (P94), web oficial (P856), artículo es.
- Wikipedia (CC BY-SA 4.0): primeras frases del artículo.
- Commons: licencia y autor de cada logo/escudo.
Guarda en CACHE/wikidata/. Uso: wikidata.py CACHE DATA
"""
import json, sys, time, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import http, leer_csv

CACHE, DATA = Path(sys.argv[1]) / "wikidata", Path(sys.argv[2])
CACHE.mkdir(parents=True, exist_ok=True)
SPARQL = "https://query.wikidata.org/sparql"
CAMPOS = """OPTIONAL{?i wdt:P154 ?logo} OPTIONAL{?i wdt:P94 ?escudo} OPTIONAL{?i wdt:P856 ?web}
OPTIONAL{?art schema:about ?i; schema:isPartOf <https://es.wikipedia.org/>}
OPTIONAL{?i rdfs:label ?label FILTER(LANG(?label)="es")} OPTIONAL{?i schema:description ?desc FILTER(LANG(?desc)="es")}"""
SEL = "SELECT ?i ?clave ?label ?desc ?logo ?escudo ?web ?art"


def sparql(q):
    st, body = http(SPARQL, accept="application/sparql-results+json", timeout=90, pausa=1, intentos=2,
                    datos=urllib.parse.urlencode({"query": q}).encode(), cabeceras={"Content-Type": "application/x-www-form-urlencoded"})
    if st != 200:
        print(f"SPARQL error {st} ({time.time() - T0:.0f}s)", file=sys.stderr, flush=True)
        return []
    return [{k: v["value"] for k, v in b.items()} for b in json.loads(body)["results"]["bindings"]]


T0 = time.time()
res = {}
res["dir3"] = sparql(f"{SEL} WHERE {{ ?i wdt:P6222 ?clave. {CAMPOS} }}")
res["ine"] = []
for p in range(1, 53):  # por provincia: la consulta completa supera el tiempo límite del servicio
    res["ine"] += sparql(f'{SEL} WHERE {{ ?i wdt:P772 ?clave. FILTER(STRSTARTS(?clave, "{p:02d}") && STRLEN(?clave) = 5) {CAMPOS} }}')
    print(f"INE {p:02d}: {len(res['ine'])} filas ({time.time() - T0:.0f}s)", file=sys.stderr, flush=True)
print(f"Wikidata: {len(res['dir3'])} filas DIR3, {len(res['ine'])} filas INE", file=sys.stderr)

# por nombre: entidades no locales (los ayuntamientos ya van por INE)
dir3_wd = {r["clave"] for r in res["dir3"]}
nombres = sorted({e["nombre"] for e in leer_csv(DATA / "empleadores.csv")
                  if e["ambito"] != "local" and e["dir3"] not in dir3_wd and len(e["nombre"]) > 6})
res["nombre"] = []
for i in range(0, len(nombres), 120):
    vals = " ".join(json.dumps(n, ensure_ascii=False) + "@es" for n in nombres[i:i + 120])
    res["nombre"] += sparql(f"""{SEL} WHERE {{ VALUES ?clave {{ {vals} }} ?i rdfs:label ?clave; wdt:P17 wd:Q29.
      FILTER NOT EXISTS {{ ?i wdt:P31 wd:Q4167410 }} {CAMPOS} }}""")
print(f"Wikidata por nombre: {len(res['nombre'])} filas para {len(nombres)} nombres", file=sys.stderr)
(CACHE / "wikidata.json").write_text(json.dumps(res, ensure_ascii=False))
print(f"SPARQL terminado ({time.time() - T0:.0f}s)", file=sys.stderr, flush=True)

# Wikipedia: introducción (3 frases) por lotes de 20 artículos
arts = sorted({urllib.parse.unquote(r["art"].rsplit("/wiki/", 1)[1]).replace("_", " ") for v in res.values() for r in v if r.get("art") and len(r["clave"]) != 11})
prev = json.loads((CACHE / "wikipedia.json").read_text()) if (CACHE / "wikipedia.json").exists() else {}
falta = [a for a in arts if a not in prev]
for i in range(0, len(falta), 20):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "extracts", "exintro": 1, "explaintext": 1,
                                "exsentences": 3, "exlimit": 20, "redirects": 1, "titles": "|".join(falta[i:i + 20])})
    st, body = http("https://es.wikipedia.org/w/api.php?" + q, timeout=30, pausa=1.0, intentos=2)
    if i % 1000 == 0:
        print(f"Wikipedia {i}/{len(falta)} ({time.time() - T0:.0f}s)", file=sys.stderr, flush=True)
        (CACHE / "wikipedia.json").write_text(json.dumps(prev, ensure_ascii=False))
    if st != 200:
        continue
    j = json.loads(body)["query"]
    alias = {r["to"]: r["from"] for r in j.get("redirects", []) + j.get("normalized", [])}
    for p in j.get("pages", {}).values():
        t = p.get("title", "")
        prev[alias.get(t, t)] = p.get("extract", "")
(CACHE / "wikipedia.json").write_text(json.dumps(prev, ensure_ascii=False))
print(f"Wikipedia: {len(prev)} extractos", file=sys.stderr)

# Commons: licencia de logos y escudos
fich = sorted({urllib.parse.unquote(r[k].rsplit("/", 1)[1]) for v in res.values() for r in v for k in ("logo", "escudo") if r.get(k)})
lic = json.loads((CACHE / "commons.json").read_text()) if (CACHE / "commons.json").exists() else {}
falta = [f for f in fich if f not in lic]
for i in range(0, len(falta), 50):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata",
                                "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|UsageTerms",
                                "titles": "|".join("File:" + f for f in falta[i:i + 50])})
    st, body = http("https://commons.wikimedia.org/w/api.php?" + q, timeout=30, pausa=1.0, intentos=2)
    if i % 1000 == 0:
        print(f"Commons {i}/{len(falta)} ({time.time() - T0:.0f}s)", file=sys.stderr, flush=True)
        (CACHE / "commons.json").write_text(json.dumps(lic, ensure_ascii=False))
    if st != 200:
        continue
    j = json.loads(body)["query"]
    alias = {r["to"]: r["from"] for r in j.get("normalized", [])}
    for p in j.get("pages", {}).values():
        t = alias.get(p.get("title", ""), p.get("title", ""))[5:]
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic[t] = {"url": ii.get("url", ""), "pagina": ii.get("descriptionurl", ""),
                  "licencia": md.get("LicenseShortName", {}).get("value", ""), "licencia_url": md.get("LicenseUrl", {}).get("value", ""),
                  "autor": md.get("Artist", {}).get("value", "")}
(CACHE / "commons.json").write_text(json.dumps(lic, ensure_ascii=False))
print(f"Commons: {len(lic)} ficheros con licencia", file=sys.stderr)
