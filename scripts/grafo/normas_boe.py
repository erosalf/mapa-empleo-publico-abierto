"""Ficha oficial de cada norma citada en los temarios, desde la legislación consolidada del BOE.

1. Descarga el catálogo completo de legislación consolidada (API de datos abiertos del BOE) a
   .cache-local/boe_consolidada.jsonl.gz (se reutiliza 7 días).
2. Resuelve cada clave de data/grafo/normas.csv («ley 39/2015», «decreto 67/2010@07», «constitucion»…)
   contra ese catálogo: rango + número oficial + año, y comunidad autónoma cuando la clave la lleva.
   Si una ley estatal y otra autonómica comparten número, decide la fecha citada («de 1 de octubre»).
3. Para las normas derogadas, lee su análisis en el BOE para saber qué norma la sustituye.

Salida: data/grafo/normas_ficha.csv
  norma, boe_id, titulo, rango, ambito, departamento, fecha, vigente, estado, sustituida_por, url, eli
Uso: python3 scripts/grafo/normas_boe.py
"""
import csv, gzip, json, re, sys, time, unicodedata, urllib.request
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
CACHE = RAIZ / ".cache-local"
CAT = CACHE / "boe_consolidada.jsonl.gz"
ANALISIS = CACHE / "boe_analisis.json"
NORMAS = RAIZ / "data/grafo/normas.csv"
SALIDA = RAIZ / "data/grafo/normas_ficha.csv"
API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada"
UA = "mapa-empleo-publico/0.3 (catalogo de empleo publico; datos abiertos)"

# rango de la clave → textos de rango del BOE
RANGO_BOE = {
    "ley": {"Ley", "Ley Orgánica"}, "lo": {"Ley Orgánica"}, "rd": {"Real Decreto"}, "rdl": {"Real Decreto-ley"},
    "rdleg": {"Real Decreto Legislativo"}, "decreto": {"Decreto"}, "dl": {"Decreto-ley"},
    "dleg": {"Decreto Legislativo"}, "orden": {"Orden"}, "ley foral": {"Ley Foral"},
    "decreto foral": {"Decreto Foral"}, "dleg foral": {"Decreto Foral Legislativo"},
    "reglamento ue": {"Reglamento"}, "directiva ue": {"Directiva"},
}
# código INE de comunidad → nombre del departamento en el BOE
CCAA_BOE = {
    "01": "Andalucía", "02": "Aragón", "03": "Principado de Asturias", "04": "Illes Balears",
    "05": "Canarias", "06": "Cantabria", "07": "Castilla y León", "08": "Castilla-La Mancha",
    "09": "Cataluña", "10": "Comunitat Valenciana", "11": "Extremadura", "12": "Galicia",
    "13": "Comunidad de Madrid", "14": "Región de Murcia", "15": "Comunidad Foral de Navarra",
    "16": "País Vasco", "17": "La Rioja", "18": "Ciudad de Ceuta", "19": "Ciudad de Melilla",
}
# claves sin número del diccionario de alias
FIJAS = {"constitucion": "BOE-A-1978-31229", "rd 14/09/1882": "BOE-A-1882-6036",
         "rd 24/07/1889": "BOE-A-1889-4763", "tue": "", "tfue": ""}
MESES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
MESES.update({"setiembre": 9, "gener": 1, "febrer": 2, "marc": 3, "maig": 5, "juny": 6, "juliol": 7, "agost": 8,
              "setembre": 9, "novembre": 11, "desembre": 12, "xaneiro": 1, "febreiro": 2, "xuno": 6, "xullo": 7,
              "outubro": 10, "decembro": 12})


def pedir(url, acepta="application/json", intentos=4):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"Accept": acepta, "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:
            if i == intentos - 1:
                raise
            time.sleep(3 * (i + 1))


def catalogo():
    CACHE.mkdir(exist_ok=True)
    if CAT.exists() and time.time() - CAT.stat().st_mtime < 7 * 86400:
        with gzip.open(CAT, "rt", encoding="utf-8") as f:
            return [json.loads(l) for l in f]
    out, off = [], 0
    while True:
        d = json.loads(pedir(f"{API}?limit=1000&offset={off}"))
        lote = d.get("data") or []
        out += lote
        print(f"  catálogo BOE: {len(out)}", file=sys.stderr)
        if len(lote) < 1000:
            break
        off += 1000
        time.sleep(0.3)
    with gzip.open(CAT, "wt", encoding="utf-8") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return out


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def indice(cat):
    idx = defaultdict(list)
    por_id = {}
    for x in cat:
        por_id[x["identificador"]] = x
        num = (x.get("numero_oficial") or "").strip()
        if not num:
            continue
        idx[(x["rango"]["texto"], num)].append(x)
        # reglamentos y directivas UE se citan «2016/679»
    return idx, por_id


def fecha_de_cita(fc):
    m = re.match(r"(\d{1,2}) (\w+)", fc or "")
    if m and m.group(2) in MESES:
        return int(m.group(1)), MESES[m.group(2)]
    return None


def elegir(cands, rango, num, anio, ccaa, fc):
    cands = [c for c in cands if c["rango"]["texto"] in RANGO_BOE.get(rango, set())
             and (c.get("fecha_disposicion") or "")[:4] == anio]
    if ccaa:
        nombre = CCAA_BOE.get(ccaa, "")
        loc = [c for c in cands if c["ambito"]["codigo"] == "2" and sin_acentos(nombre) in sin_acentos(c["departamento"]["texto"])]
        if loc:
            cands = loc
        elif rango in ("decreto", "orden", "dleg", "dl"):
            return None  # decreto autonómico que el BOE no consolida
    f = fecha_de_cita(fc)
    if f and len(cands) > 1:
        same = [c for c in cands if int(c["fecha_disposicion"][6:8]) == f[0] and int(c["fecha_disposicion"][4:6]) == f[1]]
        if same:
            cands = same
    if len(cands) > 1:
        # «Ley 3/2007» sin fecha: casi siempre es la ley ordinaria, no la orgánica del mismo número
        ordin = [c for c in cands if c["rango"]["texto"] != "Ley Orgánica"] if rango == "ley" else cands
        if ordin:
            cands = ordin
    if len(cands) > 1 and not ccaa:
        est = [c for c in cands if c["ambito"]["codigo"] == "1"]
        if est:
            cands = est
    return cands[0] if len(cands) == 1 else (cands[0] if cands and f else None)


def sustituta(boe_id, memo):
    """Norma que deroga a boe_id (su análisis en el BOE: referencias posteriores «SE DEROGA»)."""
    if boe_id in memo:
        return memo[boe_id]
    res = ""
    try:
        d = json.loads(pedir(f"{API}/id/{boe_id}/analisis")).get("data") or {}
        d = d[0] if isinstance(d, list) and d else d
        post = (d.get("referencias") or {}).get("posteriores") or []
        refs = []
        for bloque in (post if isinstance(post, list) else [post]):
            p = bloque.get("posterior") if isinstance(bloque, dict) else None
            refs += p if isinstance(p, list) else ([p] if p else [])
        for r in refs:
            rel = sin_acentos(((r.get("relacion") or {}).get("texto") or ""))
            txt = sin_acentos(r.get("texto") or "")
            # derogación total: «SE DEROGA … por Ley 39/2015» sin artículos ni apartados concretos
            if "deroga" in rel and not re.search(r"\b(art|arts|apartado|disposicion|anexo|parrafo|capitulo|titulo|seccion|letra)\b", txt):
                res = r.get("id_norma") or ""
                if res:
                    break
    except Exception as e:
        print(f"  análisis {boe_id}: {e}", file=sys.stderr)
    memo[boe_id] = res
    time.sleep(0.2)
    return res


def main():
    cat = catalogo()
    idx, por_id = indice(cat)
    memo = json.loads(ANALISIS.read_text()) if ANALISIS.exists() else {}
    filas, ok = [], 0
    with open(NORMAS, encoding="utf-8") as f:
        normas = list(csv.DictReader(f))
    for r in normas:
        k = r["norma"]
        x = None
        if k in FIJAS:
            x = por_id.get(FIJAS[k])
        elif r["numero"]:
            num = f"{r['anio']}/{r['numero']}" if r["rango"] in ("reglamento ue", "directiva ue") else f"{r['numero']}/{r['anio']}"
            cands = []
            for rb in RANGO_BOE.get(r["rango"], ()):
                cands += idx.get((rb, num), [])
            if r["rango"] == "orden":
                m = re.match(r"orden ([A-Z]+)/(\d+)/(\d{4})", k)
                if m:
                    cands = idx.get(("Orden", f"{m.group(1)}/{m.group(2)}/{m.group(3)}"), [])
                    x = cands[0] if cands else None
            if x is None and cands:
                x = elegir(cands, r["rango"], r["numero"], r["anio"], r["ccaa"], r["fecha_cita"])
        if not x and r["rango"] in ("reglamento ue", "directiva ue") or k in ("tue", "tfue"):
            # Derecho de la UE: no está en la consolidada del BOE; ficha en EUR-Lex por su ELI
            if k == "tue":
                t, u = "Tratado de la Unión Europea", "https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:12016M/TXT"
            elif k == "tfue":
                t, u = "Tratado de Funcionamiento de la Unión Europea", "https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:12016E/TXT"
            else:
                tipo = "reg" if r["rango"] == "reglamento ue" else "dir"
                t = f"{'Reglamento' if tipo == 'reg' else 'Directiva'} (UE) {r['anio']}/{r['numero']}"
                u = f"https://eur-lex.europa.eu/eli/{tipo}/{r['anio']}/{r['numero']}/oj?locale=es"
            filas.append([k, "", t, "Derecho de la UE", "Unión Europea", "", "", "", "", "", u, u if "eli" in u else ""])
            ok += 1
            continue
        if not x:
            filas.append([k] + [""] * 11)
            continue
        ok += 1
        vigente = "no" if x.get("vigencia_agotada") == "S" else "si"
        sust = ""
        if vigente == "no" and int(r["convocatorias"] or 0) >= 1:
            sid = sustituta(x["identificador"], memo)
            sust = sid
        filas.append([k, x["identificador"], x["titulo"], x["rango"]["texto"], x["ambito"]["texto"],
                      x["departamento"]["texto"], x.get("fecha_disposicion", ""), vigente,
                      x["estado_consolidacion"]["texto"], sust, x.get("url_html_consolidada", ""), x.get("url_eli", "")])
    ANALISIS.write_text(json.dumps(memo))
    with open(SALIDA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["norma", "boe_id", "titulo", "rango", "ambito", "departamento", "fecha", "vigente", "estado",
                    "sustituida_por", "url", "eli"])
        w.writerows(filas)
    pesos = {r["norma"]: int(r["temas"]) for r in normas}
    citas_ok = sum(pesos[f[0]] for f in filas if f[1] or f[10])
    print(json.dumps({"normas": len(filas), "con_ficha": ok, "citas_con_ficha": round(citas_ok / max(sum(pesos.values()), 1), 3)}))


if __name__ == "__main__":
    sys.exit(main())
