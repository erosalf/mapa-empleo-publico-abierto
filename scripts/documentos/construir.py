#!/usr/bin/env python3
"""Une lo extraído del BOE y de las webs de los procesos en una lista de documentos por convocatoria.

Salidas:
- data/documentos/documentos.csv: una fila por convocatoria y documento (tipo, título, enlace oficial, fuente, confianza).
- data/documentos/cobertura.csv: cuántas convocatorias tienen cada tipo de documento, por ámbito de la entidad.
(La web los lee de web/datos/documentos.json, que genera scripts/documentos/web.py a partir de estos ficheros.)
Uso: construir.py CACHE DATA
"""
import csv, glob, gzip, json, re, sys, urllib.parse
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import norm, leer_csv, escribir_csv, RAIZ
from privacidad import limpia_obj
from web_datos import puesto
from documentos.webs import tipo_doc
from documentos.anuncios import tipo_enlace

CACHE = Path(sys.argv[1])
DATA = Path(sys.argv[2])
OUT = DATA / "documentos"
WEB = RAIZ / "web" / "datos"
IPS = "https://ips.redsara.es/IPSC/secure/buscarConvocatorias"
TIPOS = ["bases", "temario", "solicitud", "examen", "plantilla", "web", "seguimiento", "anterior"]
MESES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}


def fecha_iso(t):
    m = re.match(r"(\d{1,2}) de (\w+) de (\d{4})", t or "")
    if m and m.group(2) in MESES:
        return f"{m.group(3)}-{MESES[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return ""


def fecha_es(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if len(iso) == 10 else iso


def main():
    pubs = []
    for f in sorted(glob.glob(str(DATA / "publicaciones" / "boe-*.csv"))):
        pubs += leer_csv(f)
    por_id = {p["id"]: p for p in pubs}

    # Publicaciones de otros boletines (si ya las hay): para enlazar las bases a su anuncio concreto
    otros = defaultdict(list)  # (boletin, fecha) -> [pub]
    for f in glob.glob(str(DATA / "publicaciones" / "*.csv")):
        if Path(f).name.startswith("boe-"):
            continue
        for p in leer_csv(f):
            otros[(p.get("boletin", ""), p.get("fecha", ""))].append(p)
    boletines = {b["id"]: b for b in leer_csv(DATA / "boletines.csv")}
    ficha = {r["uid"]: r for r in leer_csv(DATA / "fichas.csv")} if (DATA / "fichas.csv").exists() else {}

    det = {}
    for f in (CACHE / "boe").glob("*.jsonl"):
        for linea in f.open(encoding="utf-8"):
            r = json.loads(linea)
            det[r["id"]] = r
    paginas = {}
    fp = CACHE / "webs" / "paginas.jsonl"
    if fp.exists():
        for linea in fp.open(encoding="utf-8"):
            r = json.loads(linea)
            paginas[r["url"]] = r
    semillas = leer_csv(RAIZ / "referencia" / "webs_examenes.csv")
    for s in semillas:
        s["re"] = re.compile(s["patron"])

    # Seguimiento: posteriores que declara la convocatoria + convocatorias que declaran como anteriores sus actos
    seguimiento = defaultdict(dict)
    for i, r in det.items():
        for ref, palabra, texto in r.get("posteriores", []):
            seguimiento[i][ref] = f"{palabra.capitalize()} {texto}".strip()
        for ref, palabra, texto in r.get("anteriores", []):
            if ref in por_id and por_id[ref]["tipo_acto"] == "convocatoria" and i in por_id:
                p = por_id[i]
                seguimiento[ref].setdefault(i, p["titulo"][:200])

    # Convocatorias anteriores del mismo cuerpo o puesto y la misma entidad
    def clave(p):
        e = p["epigrafe"]
        if re.match(r"(?i)^(cuerpo|escala|carrera|subescala)", e):
            return (p["entidad_uid"], norm(e))
        pu = puesto(p["plazas"], p["titulo"])
        return (p["entidad_uid"], norm(pu)) if pu and p["entidad_uid"] else None

    convs = [p for p in pubs if p["tipo_acto"] == "convocatoria" and p["proceso"] in ("ingreso", "docente_universitario", "otro")]
    convs.sort(key=lambda p: (p["fecha"], p["id"]))
    previas = defaultdict(list)
    anteriores = {}
    for p in convs:
        k = clave(p)
        if k:
            anteriores[p["id"]] = [a for a in previas[k] if por_id[a]["fecha"] < p["fecha"]][-4:]  # no las del mismo día (otros turnos)
            previas[k].append(p["id"])

    VACIAS = set("plaza plazas puesto puestos personal laboral funcionario funcionaria escala subescala grupo turno libre acceso "
                 "convocatoria proceso selectivo tecnico tecnica auxiliar ayudante administracion general especial servicio servicios "
                 "universidad ayuntamiento oficial primer segundo tercer ejercicio".split())

    VACIAS.update("mediante contrato relevo ingreso resolucion sistema concurso oposicion promocion interna mediante "
                  "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre "
                  "categoria clase cuerpo cuerpos escalas vacante vacantes plantilla carrera".split())

    def fichas_puesto(p):
        """Palabras del puesto convocado (de las plazas o del cuerpo), sin las del nombre de la entidad."""
        base = p["plazas"] or (p["epigrafe"] if re.match(r"(?i)^(cuerpo|escala|subescala)", p["epigrafe"]) else "")
        ent = set(norm(p["entidad_nombre"]).split())
        return {w for w in norm(base).split() if len(w) >= 5 and w not in VACIAS and w not in ent}

    def docs_web(url, palabras=None):
        """Documentos hallados en una página. Si la página tiene muchos exámenes de procesos distintos, solo los que
        comparten alguna palabra significativa con el puesto de la convocatoria."""
        pg = paginas.get(url)
        if not pg:
            return []
        n_ex = sum(1 for d in pg["docs"] if d[1] in ("examen", "plantilla"))
        filtra = palabras is not None and n_ex > 8
        out = []
        for d in pg["docs"]:
            href, _, texto, ctx, anio = d[:5]
            tipo = tipo_doc(texto, urllib.parse.unquote(href.rsplit("/", 1)[-1]))  # se reclasifica con las reglas actuales
            if tipo in ("examen", "plantilla", "temario", "solicitud", "bases"):
                if filtra and not (palabras & set(norm(texto + " " + ctx + " " + href.rsplit("/", 1)[-1]).split())):
                    continue
                t = texto if not ctx or ctx.lower() in texto.lower() else f"{texto} · {ctx[-90:]}"
                out.append((tipo, t[:160], href, "web_proceso", "enlace_oficial", anio))
        return out

    filas = []
    cob = defaultdict(Counter)
    for p in convs:
        i = p["id"]
        r = det.get(i)
        docs = []
        add = lambda *d: docs.append(d)
        boe_pdf, boe_html = p["url_pdf"], p["url_html"]
        if r:
            # Bases
            if r["bases_aqui"]:
                add("bases", "Bases completas en el texto de la convocatoria (BOE)", boe_pdf, "boe", "texto_boe", "")
            else:
                for b, n, f in (r["bases_boletin"] or r["convocatoria_boletin"]):
                    bol = boletines.get(b, {})
                    fi = fecha_iso(f)
                    url, conf = bol.get("url", ""), "boletin_citado"
                    cand = [o for o in otros.get((b, fi), []) if o.get("entidad_uid") == p["entidad_uid"]]
                    if len(cand) == 1:
                        url, conf = cand[0].get("url_html") or cand[0].get("url_pdf") or url, "anuncio_enlazado"
                    nombre = bol.get("siglas") or bol.get("nombre") or b
                    t = f"Bases en el {nombre}" + (f" n.º {n}" if n else "") + (f" de {fecha_es(fi) or f}" if f else "")
                    if url:
                        add("bases", t, url, "boletin_citado", conf, "")
                for u, t, _ in r["enlaces"]:
                    if t == "bases_web":
                        add("bases", "Bases en la web del convocante", u, "boe", "texto_boe", "")
                add("bases", "Anuncio de la convocatoria en el BOE (extracto y plazo de solicitudes)", boe_pdf, "boe", "extracto_boe", "")
            # Temario
            if r["temario_aqui"]:
                t = "Temario en el BOE: " + r["temario_anexo"] if r["temario_anexo"] else "Temario en el texto de la convocatoria (BOE)"
                add("temario", t, boe_pdf, "boe", "texto_boe", "")
            elif not r["bases_aqui"] and r["bases_boletin"]:
                b = r["bases_boletin"][0][0]
                add("temario", f"Temario: normalmente es un anexo de las bases ({(boletines.get(b) or {}).get('siglas') or b})",
                    next((d[2] for d in docs if d[0] == "bases"), boe_pdf), "boletin_citado", "probable", "")
            # Solicitud
            ins = [(u, t) for u, t, _ in r["enlaces"] if t == "inscripcion"]
            for u, _ in ins[:2]:
                t = "Inscripción electrónica en el Punto de Acceso General (IPS, modelo 790)" if "redsara" in u or "/ips" in u.lower() else "Solicitud en la sede electrónica"
                add("solicitud", t, u, "boe", "texto_boe", "")
            if r["modelo_790"] and not any("redsara" in u for u, _ in ins):
                add("solicitud", "Inscripción electrónica en el Punto de Acceso General (IPS, modelo 790)", IPS, "boe", "texto_boe", "")
            if r["solicitud_anexo"]:
                add("solicitud", f"Modelo en el BOE: {r['solicitud_anexo']}", boe_pdf, "boe", "texto_boe", "")
            for u, t, _ in r["enlaces"]:
                if t == "tasa":
                    add("solicitud", "Pago de la tasa por derechos de examen", u, "boe", "texto_boe", "")
                    break
            # Webs del proceso y lo que se ha encontrado en ellas
            webs = [u for u, t, _ in r["enlaces"] if t in ("web_proceso", "sede", "bases_web")]
            for u in webs[:3]:
                pg = paginas.get(u, {})
                t = "Web del proceso (anuncios, ejercicios y plantillas)" + (f": {pg['titulo'][:90]}" if pg.get("titulo") else "")
                add("web", t, u, "boe", "texto_boe", "")
                for d in docs_web(u, fichas_puesto(p)):
                    add(*d)
        else:
            add("bases", "Disposición en el BOE", boe_pdf, "boe", "pendiente_analizar", "")
        # Ejercicios oficiales de convocatorias anteriores (páginas de referencia)
        texto_conv = norm(" ".join([p["titulo"], p["epigrafe"], p["plazas"]]))
        for s in semillas:
            if s["re"].search(texto_conv):
                add("web", f"Ejercicios de convocatorias anteriores: {s['descripcion']}", s["url"], "referencia", "enlace_oficial", "")
                for d in docs_web(s["url"]):
                    add(*d)
        # Seguimiento en el BOE y convocatorias anteriores del mismo cuerpo
        for ref, t in sorted(seguimiento.get(i, {}).items()):
            add("seguimiento", t[:200], f"https://www.boe.es/diario_boe/txt.php?id={ref}", "boe", "texto_boe", ref.split("-")[2])
        for a in anteriores.get(i, []):
            pa = por_id[a]
            add("anterior", f"{fecha_es(pa['fecha'])}: {pa['titulo'][:110]}", pa["url_html"], "boe", "mismo_cuerpo", pa["fecha"][:4])
            # documentos de examen que se encontraron para esa convocatoria anterior
            ra = det.get(a)
            if ra:
                for u, t, _ in ra["enlaces"]:
                    if t in ("web_proceso", "sede", "bases_web"):
                        for d in docs_web(u, fichas_puesto(p)):
                            if d[0] in ("examen", "plantilla"):
                                add(*d)
        # Quitar duplicados (mismo enlace y tipo), limitar exámenes
        vistos, finales, n_ex = set(), [], 0
        for d in docs:
            k = (d[0], d[2])
            if k in vistos:
                continue
            vistos.add(k)
            if d[0] in ("examen", "plantilla"):
                n_ex += 1
                if n_ex > 40:
                    continue
            finales.append(d)
        for d in finales:
            filas.append({"convocatoria": i, "tipo": d[0], "titulo": d[1], "url": d[2], "fuente": d[3], "confianza": d[4], "anio": d[5]})
        amb = (ficha.get(p["entidad_uid"]) or {}).get("ambito", "") or "sin_entidad"
        tipos = {d[0] for d in finales if d[4] not in ("probable", "pendiente_analizar", "extracto_boe")}
        cob[amb]["convocatorias"] += 1
        cob[amb]["analizadas"] += 1 if r else 0
        for t in TIPOS:
            cob[amb][t] += 1 if t in tipos else 0
        cob[amb]["temario_probable"] += 1 if any(d[0] == "temario" and d[4] == "probable" for d in finales) else 0
        cob[amb]["bases_en_otro_boletin"] += 1 if any(d[3] == "boletin_citado" and d[0] == "bases" for d in finales) else 0

    # Convocatorias de otros boletines (diarios autonómicos, BOP, CIDO, webs) con su anuncio leído (documentos/anuncios.py)
    anun = {}
    for f in sorted((CACHE / "anuncios").glob("*.jsonl")) if (CACHE / "anuncios").exists() else []:
        for linea in f.open(encoding="utf-8"):
            try:
                r = json.loads(linea)
            except ValueError:
                continue
            if r.get("status") == 200 or r["id"] not in anun:
                anun[r["id"]] = r
    # Lo ya publicado de anuncios que esta caché no tiene (p. ej. leídos en otro ordenador) se conserva
    publicados = defaultdict(list)
    if (OUT / "documentos.csv.gz").exists():
        with gzip.open(OUT / "documentos.csv.gz", "rt", encoding="utf-8", newline="") as fh:
            for f in csv.DictReader(fh):
                publicados[f["convocatoria"]].append(f)
    n_otros = n_conservados = 0
    for lista in otros.values():
        for p in lista:
            r = anun.get(p["id"])
            if p.get("tipo_acto") != "convocatoria" or p.get("proceso") == "provision_puestos":
                continue
            previos = publicados.get(p["id"], []) if not r or r.get("status") != 200 else []
            if not r and not previos:
                continue
            n_otros += 1
            n_conservados += 1 if previos else 0
            bol = boletines.get(p["boletin"], {})
            nombre = bol.get("siglas") or bol.get("nombre") or p["boletin"].upper()
            url = p["url_html"] or p["url_pdf"]
            docs = []
            add = lambda *d: docs.append(d)
            if previos:
                docs = [(f["tipo"], f["titulo"], f["url"], f["fuente"], f["confianza"], f["anio"]) for f in previos]
            elif r.get("status") != 200:
                add("bases", f"Anuncio en el {nombre}", url, p["boletin"], "pendiente_analizar", "")
            else:
                if r.get("bases_aqui"):
                    add("bases", f"Bases completas en el anuncio ({nombre})", r.get("bases_url") or url, p["boletin"], "texto_boletin", "")
                for u, t, txt in r.get("docs", []):
                    t = tipo_enlace(u, txt) or t  # se reclasifica con las reglas actuales
                    if t in ("bases", "temario", "solicitud") and u != r.get("bases_url"):
                        nombre_doc = {"bases": "Documento de bases", "temario": "Temario", "solicitud": "Modelo de solicitud"}[t]
                        if not txt or re.match(r"(?i)^(https?://|www\.)", txt) or len(txt) < 4 or re.match(r"(?i)^(pdf|descargar|descarregar|document|enlla[cç]|enlace|aqu[ií]|veure|ver)$", txt.strip()):
                            txt = nombre_doc
                        add(t, f"{txt} (enlazado desde el anuncio)"[:160], u, p["boletin"], "enlace_oficial", "")
                if not r.get("bases_aqui"):
                    add("bases", f"Anuncio de la convocatoria ({nombre})", url, p["boletin"], "extracto_boletin", "")
                if r.get("temario_aqui"):
                    t = f"Temario ({r['n_temas']} temas): {r['temario_anexo']}" if r.get("temario_anexo") else f"Temario en el anuncio ({r['n_temas']} temas)"
                    add("temario", t[:160], r.get("temario_url") or url, p["boletin"], "texto_boletin", "")
                if r.get("solicitud_anexo"):
                    add("solicitud", f"Modelo de solicitud: {r['solicitud_anexo']}"[:160], r.get("solicitud_url") or url, p["boletin"], "texto_boletin", "")
                for u, t, _ in r.get("enlaces", []):
                    if t == "inscripcion":
                        add("solicitud", "Solicitud en la sede electrónica", u, p["boletin"], "texto_boletin", "")
                    elif t == "tasa":
                        add("solicitud", "Pago de la tasa por derechos de examen", u, p["boletin"], "texto_boletin", "")
                    elif t in ("web_proceso", "sede", "bases_web"):
                        add("web", "Web del proceso", u, p["boletin"], "texto_boletin", "")
            vistos, finales = set(), []
            for d in docs:
                if (d[0], d[2]) not in vistos:
                    vistos.add((d[0], d[2])); finales.append(d)
            for d in finales[:25]:
                filas.append({"convocatoria": p["id"], "tipo": d[0], "titulo": d[1], "url": d[2], "fuente": d[3], "confianza": d[4], "anio": d[5]})
            amb = (ficha.get(p.get("entidad_uid", "")) or {}).get("ambito", "") or "sin_entidad"
            amb = f"{amb} (otros boletines)"
            tipos = {d[0] for d in finales if d[4] not in ("probable", "pendiente_analizar", "extracto_boletin")}
            cob[amb]["convocatorias"] += 1
            leido = any(d[4] != "pendiente_analizar" for d in finales) if previos else r.get("status") == 200
            cob[amb]["analizadas"] += 1 if leido else 0
            for t in TIPOS:
                cob[amb][t] += 1 if t in tipos else 0
    print(f"Convocatorias de otros boletines con anuncio leído: {n_otros} ({n_conservados} conservadas de la versión publicada)", file=sys.stderr)

    # Documentos que solo están en la web de la entidad (referencia/documentos_externos.csv)
    ya = {(f["convocatoria"], f["tipo"], f["url"]) for f in filas}
    ids = set(por_id) | {p["id"] for lista in otros.values() for p in lista}
    for r in leer_csv(RAIZ / "referencia" / "documentos_externos.csv"):
        if r["convocatoria"] in ids and (r["convocatoria"], r["tipo"], r["url"]) not in ya:
            filas.append(r)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "documentos.csv").unlink(missing_ok=True)
    with gzip.open(OUT / "documentos.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["convocatoria", "tipo", "titulo", "url", "fuente", "confianza", "anio"])
        w.writeheader()
        w.writerows(map(limpia_obj, filas))
    campos = ["ambito", "convocatorias", "analizadas"] + TIPOS + ["temario_probable", "bases_en_otro_boletin"]
    tot = Counter()
    filas_cob = []
    for amb, c in sorted(cob.items(), key=lambda x: -x[1]["convocatorias"]):
        tot.update(c)
        filas_cob.append({"ambito": amb, **c})
    filas_cob.append({"ambito": "TOTAL", **tot})
    escribir_csv(OUT / "cobertura.csv", filas_cob, campos)
    print(f"Documentos: {len(filas)} enlaces para {len(convs)} convocatorias; analizadas {tot['analizadas']}; "
          + ", ".join(f"{t} {tot[t]}" for t in TIPOS), file=sys.stderr)


if __name__ == "__main__":
    main()
