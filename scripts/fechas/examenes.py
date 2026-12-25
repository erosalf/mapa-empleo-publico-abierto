#!/usr/bin/env python3
"""Fechas de examen anunciadas en el BOE.

Lee el texto (XML) de las disposiciones del BOE que suelen anunciar la fecha de los ejercicios (listas de admitidos,
tribunales, correcciones y otros actos de procesos de ingreso, y las disposiciones posteriores de cada convocatoria
cuyo resumen habla de ejercicios o fechas) y saca las fechas futuras que aparecen junto a «ejercicio», «prueba»,
«examen», «celebración»... Enlaza cada anuncio con su convocatoria por las referencias que publica el propio BOE.

Caché: CACHE/boe.jsonl (un registro por disposición). Salida: DATA/fechas/examenes.csv
Uso: examenes.py CACHE_DOCS DATA [minutos] [hilos]
"""
import csv, datetime as dt, glob, json, re, sys, time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

VERSION = 2
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
         "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
R_MES = "|".join(MESES)
R_FECHA = re.compile(r"\b(\d{1,2})(?:º|\.º)?\s+de\s+(" + R_MES + r")(?:\s+(?:de|del)\s+(\d{4}))?"
                     r"|\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b", re.I)
EXAMEN = re.compile(r"ejercicio|prueba|examen|llamamiento|celebraci[oó]n|realizaci[oó]n|audici[oó]n|entrevista|"
                    r"lectura (p[uú]blica|del)|sesi[oó]n|comparecer|convoca(r)? a (los|las) (aspirantes|personas|opositor)", re.I)
# fechas que no son de examen: la de la propia resolución, la de un boletín, la de una norma, un plazo...
ANTES_NO = re.compile(r"(resoluci[oó]n|orden|acuerdo|decreto|anuncio|bolet[ií]n|\bboe\b|\bbop\b|diario oficial|publicad[ao]s?"
                      r"|de fecha|convocad[ao]s? (por|mediante)|firmad|ley|instrucci[oó]n|circular|hasta (el )?(d[ií]a )?"
                      r"|plazo|antes del?|a partir del?|desde el|nacid[oa]s?|cumplid|edad|aprobad[ao]s? (por|mediante|el)"
                      r"|sesi[oó]n (celebrada|de)|reuni[oó]n|celebrad[ao] el|realizad[ao] el|de \d{1,2} de)\W*(\w+\W+){0,2}$", re.I)
# una fecha sin año («el día 27 de febrero») solo vale si el texto la presenta como la del examen; si no, casi siempre es
# la de una norma o un boletín citados («Orden PJC/144/2026, de 24 de febrero», «BOE de 22 de diciembre»)
ANTES_SI = re.compile(r"(\bd[ií]as?|\bser[aá]n?|\bcelebrar[aá]n?|\bcelebrarse|\btendr[aá]n? lugar|\brealizar[aá]n?|\bcabo)\W+((el|los|en|d[ií]as?|pr[oó]ximo)\W+){0,3}$", re.I)
CITA = re.compile(r"(\d+/\d{4}|\bn[uú]m(ero|\.)? ?\d+|bolet[ií]n[^.;]{0,40}|\bboe\b)[»”\")\W]*(de|del)?\W*(d[ií]a\W*)?$", re.I)
ORDINAL = re.compile(r"\b(primer|segundo|tercer|cuarto|quinto|sexto|[uú]nico)\s+ejercicio|\b(primera|segunda|tercera|cuarta|[uú]nica)\s+prueba"
                     r"|prueba (de \w+|f[ií]sica|pr[aá]ctica|te[oó]rica|psicot[eé]cnica|de conocimientos)|ejercicio (te[oó]rico|pr[aá]ctico|de (?!la\b|los\b|las\b|el\b)\w+)"
                     r"|entrevista|audici[oó]n|reconocimiento m[eé]dico|lectura", re.I)
HORA = re.compile(r"a las (\d{1,2})(?:[:.,](\d{2}))?\s*(h\b|horas)?", re.I)


def _fecha(m, ref):
    try:
        if m.group(1):
            d, mes = int(m.group(1)), MESES[m.group(2).lower()]
            y = int(m.group(3)) if m.group(3) else ref.year
            f = dt.date(y, mes, d)
            if not m.group(3) and f < ref:
                f = dt.date(y + 1, mes, d)
            return f
        return dt.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
    except (ValueError, KeyError):
        return None


def parrafos(root):
    t = root.find("texto")
    out = []
    if t is None:
        return out
    for el in t.iter():
        if el.tag in ("p", "td", "th"):
            s = " ".join(" ".join(el.itertext()).split())
            if s:
                out.append(s)
    return out


def referencias(root, tipo):
    return [[r.get("referencia", ""), (r.findtext("palabra") or "").strip(), " ".join((r.findtext("texto") or "").split())[:200]]
            for r in root.findall(f"analisis/referencias/{tipo}/*") if r.get("referencia")]


def fechas_examen(ps, pub):
    """[[fecha ISO, hora, ejercicio, contexto]] de las fechas posteriores a la publicación que acompañan a un ejercicio."""
    out, vistos = [], set()
    for k, p in enumerate(ps):
        frases = re.split(r"(?<=[.;])\s+(?=[A-ZÁÉÍÓÚ])", p)
        for j, fr in enumerate(frases):
            ctx = fr if EXAMEN.search(fr) else ""
            if not ctx and len(fr) < 120:  # celda de tabla o frase corta: mira lo anterior
                prev = (frases[j - 1] if j else ps[k - 1] if k else "")
                if EXAMEN.search(prev):
                    ctx = prev + " " + fr
            if not ctx:
                continue
            for m in R_FECHA.finditer(fr):
                antes = fr[max(0, m.start() - 60):m.start()]
                if ANTES_NO.search(antes) or CITA.search(antes):
                    continue
                if m.group(1) and not m.group(3) and not ANTES_SI.search(antes):
                    continue
                f = _fecha(m, pub)
                if not f or f <= pub or (f - pub).days > 400:
                    continue
                tras = fr[m.end():m.end() + 60]
                h = HORA.search(tras) or HORA.search(fr[max(0, m.start() - 40):m.start()])
                hora = f"{int(h.group(1)):02d}:{h.group(2) or '00'}" if h and int(h.group(1)) < 24 else ""
                o = ORDINAL.search(ctx)
                ej = (o.group(0)[0].upper() + o.group(0)[1:].lower()) if o else "Ejercicio"
                clave = (f.isoformat(), ej.lower())
                if clave in vistos:
                    continue
                vistos.add(clave)
                c = " ".join(ctx.split())
                i = max(0, c.find(m.group(0)) - 120)
                out.append([f.isoformat(), hora, ej[:60], ("…" if i else "") + c[i:i + 240]])
    return out[:12]


def analizar(xml_bytes, fecha_pub):
    root = ET.fromstring(xml_bytes)
    pub = dt.date.fromisoformat(fecha_pub)
    md = root.find("metadatos")
    return {"version": VERSION, "titulo": ((md.findtext("titulo") if md is not None else "") or "")[:300],
            "examenes": fechas_examen(parrafos(root), pub), "anteriores": referencias(root, "anteriores")[:10]}


TITULO_EXAMEN = re.compile(r"ejercicio|prueba|examen|fecha|celebraci|lugar|llamamiento|admitid|tribunal", re.I)
INTERESA = {"admitidos", "tribunal", "correccion", "otro", "resultado"}


def main():
    from comun import http
    from privacidad import limpia_obj
    cache = Path(sys.argv[1]) / "fechas"; cache.mkdir(parents=True, exist_ok=True)
    data = Path(sys.argv[2])
    minutos = float(sys.argv[3]) if len(sys.argv) > 3 else 20
    hilos = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    fcache = cache / "boe.jsonl"
    hechos = {}
    if fcache.exists():
        for l in fcache.open(encoding="utf-8"):
            try:
                r = json.loads(l)
            except Exception:
                continue
            if r.get("version", 0) >= VERSION:
                hechos[r["id"]] = r
    # candidatas: actos posteriores de procesos de ingreso publicados en el BOE ...
    cand = {}
    for f in sorted(glob.glob(str(data / "publicaciones" / "boe-*.csv"))):
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["proceso"] != "provision_puestos" and (r["tipo_acto"] in INTERESA and TITULO_EXAMEN.search(r["titulo"])
                                                            or r["tipo_acto"] == "admitidos"):
                    cand[r["id"]] = r["fecha"]
    # ... y las disposiciones posteriores de cada convocatoria que hablan de ejercicios o fechas
    posteriores = {}  # anuncio -> convocatoria
    for f in glob.glob(str(Path(sys.argv[1]) / "boe" / "*.jsonl")):
        for l in open(f, encoding="utf-8"):
            try:
                r = json.loads(l)
            except Exception:
                continue
            for ref, pal, txt in r.get("posteriores", []):
                if re.search(r"ejercicio|prueba|examen|celebraci|fecha|admitid", txt, re.I):
                    posteriores.setdefault(ref, r["id"])
                    cand.setdefault(ref, "")
    pend = sorted((i for i in cand if i not in hechos), reverse=True)
    print(f"Fechas de examen: {len(cand)} candidatas, {len(hechos)} ya leídas, {len(pend)} pendientes", file=sys.stderr)
    fin = time.time() + minutos * 60

    def uno(i):
        if time.time() > fin:
            return None
        st, body = http(f"https://www.boe.es/diario_boe/xml.php?id={i}", timeout=60, pausa=0.2)
        if st != 200 or not body:
            return None
        try:
            root = ET.fromstring(body)
            fp = cand[i] or (root.findtext("metadatos/fecha_publicacion") or "")
            fp = fp if "-" in fp else f"{fp[:4]}-{fp[4:6]}-{fp[6:8]}"
            d = analizar(body, fp)
        except Exception as e:
            print("error", i, repr(e)[:100], file=sys.stderr)
            return None
        d.update(id=i, fecha=fp, leido=dt.date.today().isoformat())
        return d

    n = 0
    with ThreadPoolExecutor(hilos) as ex, fcache.open("a", encoding="utf-8") as out:
        for d in ex.map(uno, pend):
            if d:
                out.write(json.dumps(limpia_obj(d), ensure_ascii=False) + "\n")
                hechos[d["id"]] = d
                n += 1
    print(f"Fechas de examen: {n} leídas ahora, {len(pend) - n} quedan", file=sys.stderr)
    with fcache.open("w", encoding="utf-8") as fh:
        for r in sorted(hechos.values(), key=lambda x: x["id"]):
            fh.write(json.dumps(limpia_obj(r), ensure_ascii=False) + "\n")

    conv_ids = set()
    for f in sorted(glob.glob(str(data / "publicaciones" / "boe-*.csv"))):
        with open(f, newline="", encoding="utf-8") as fh:
            conv_ids |= {r["id"] for r in csv.DictReader(fh) if r["tipo_acto"] == "convocatoria"}
    filas = []
    for r in hechos.values():
        conv = posteriores.get(r["id"]) or next((a[0] for a in r.get("anteriores", []) if a[0] in conv_ids), "")
        for f, hora, ej, ctx in r.get("examenes", []):
            filas.append({"anuncio": r["id"], "fecha_anuncio": r.get("fecha", ""), "convocatoria": conv, "fecha_examen": f,
                          "hora": hora, "ejercicio": ej, "contexto": ctx, "titulo_anuncio": r.get("titulo", "")})
    filas.sort(key=lambda x: (x["fecha_examen"], x["anuncio"]))
    (data / "fechas").mkdir(exist_ok=True)
    with open(data / "fechas" / "examenes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["fecha_examen", "hora", "ejercicio", "convocatoria", "anuncio", "fecha_anuncio", "titulo_anuncio", "contexto"])
        w.writeheader(); w.writerows(map(limpia_obj, filas))
    con = sum(1 for r in hechos.values() if r.get("examenes"))
    print(f"Fechas de examen: {len(filas)} fechas en {con} de {len(hechos)} disposiciones leídas; "
          f"{sum(1 for x in filas if x['convocatoria'])} enlazadas a su convocatoria", file=sys.stderr)


if __name__ == "__main__":
    main()
