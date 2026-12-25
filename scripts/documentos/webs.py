#!/usr/bin/env python3
"""Lee las páginas web de los procesos selectivos (las que citan las convocatorias del BOE) y las páginas oficiales de
ejercicios de convocatorias anteriores (referencia/webs_examenes.csv), y apunta los enlaces a documentos:
exámenes y cuestionarios, plantillas de respuestas, temarios, bases, solicitudes y listas.

No descarga los documentos: solo guarda su enlace oficial, el texto del enlace y la página donde aparece.
Salida: CACHE/webs/paginas.jsonl (una línea por página leída; se vuelve a leer cada 14 días).
Uso: webs.py CACHE DATA [minutos] [hilos]
"""
import bisect, csv, datetime as dt, html, json, re, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import http, sin_acentos, RAIZ
from privacidad import limpia_obj

CACHE = Path(sys.argv[1]) / "webs"; CACHE.mkdir(parents=True, exist_ok=True)
BOE = Path(sys.argv[1]) / "boe"
MINUTOS = float(sys.argv[3]) if len(sys.argv) > 3 else 20
HILOS = int(sys.argv[4]) if len(sys.argv) > 4 else 6
HOY = dt.date.today()
FICH = CACHE / "paginas.jsonl"

EXAMEN_FUERTE = r"cuadernillo|cuestionario|enunciado|examen(es)?\b|supuestos? practicos?|caso practico|test\b|preguntas (del|de la|primer|segund|tercer)|" \
    r"^(primer|segundo|tercer|cuarto|quinto|unico)? ?ejercicio|^prueba (escrita|teorica|practica|de conocimientos)"
ADMIN = r"preguntas frecuentes|\bfaq\b|nota informativa|fecha|lugar|hora\b|criterios|admitid|excluid|aprobad|calificacion|puntuacion|" \
    r"llamamiento|tribunal|resolucion|relacion de|listado|lista |acta|alegacion|revision|aplazad|conserva|normas|instrucciones|anuncio|correccion de errores|modifica"


def tipo_doc(texto, nombre=""):
    """Tipo de un documento enlazado según el texto del enlace (y, si no dice nada, el nombre del fichero)."""
    for t in (texto, nombre):
        t = sin_acentos((t or "").lower()).strip()
        if not t:
            continue
        if re.search(r"plantilla|respuestas correctas|hoja de respuestas|soluciones|clave de respuestas", t) and not re.search(r"criterios|alegaciones a la|recurso", t):
            return "plantilla"
        if re.search(EXAMEN_FUERTE, t) and not re.search(ADMIN, t):
            return "examen"
        if re.search(r"temario|\bprograma\b|programa de materias", t) and not re.search(ADMIN, t):
            return "temario"
        if re.search(r"solicitud|instancia|formulario|modelo 790|impreso|autobaremo", t) and not re.search(r"admitid|excluid", t):
            return "solicitud"
        if re.search(r"\bbases\b", t) and not re.search(ADMIN, t):
            return "bases"
        if re.search(ADMIN + r"|convocatoria", t):
            return "lista"
    return ""


DOC_EXT = re.compile(r"\.(pdf|docx?|odt|xlsx?|zip)(\?|$)|/documents/|/files/|download|descarga|getfile|ficheros?/|documento", re.I)
SEGUIR = re.compile(r"ejercicios? (de )?(convocatorias|procesos|anos|oposiciones)? ?anteriores|examenes anteriores|convocatorias anteriores|"
                    r"historico|procesos selectivos anteriores|pruebas anteriores|ejercicios realizados|modelos de examen")
RAIZ_DOM = re.compile(r"^https?://[^/]+/?(index\.\w+|es|es/|inicio|home)?$", re.I)
GENERICAS = re.compile(r"administracion\.gob\.es|boe\.es|ips\.redsara|redsara\.es|agenciatributaria|aepd\.es|europa\.eu|"
                       r"facebook|twitter|x\.com|youtube|instagram|linkedin", re.I)


def anio(texto):
    m = re.findall(r"\b(19[9]\d|20[0-3]\d)\b", texto)
    return max(m) if m else ""


def enlaces(base, cuerpo):
    try:
        t = cuerpo.decode("utf-8")
    except UnicodeDecodeError:
        t = cuerpo.decode("latin-1", "replace")
    t = re.sub(r"<(script|style|nav|footer|header)\b.*?</\1>", " ", t, flags=re.S | re.I)
    titulo = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
    # Encabezados (o textos destacados) con un año: dan contexto a enlaces como «Primer ejercicio»
    cabs = []
    for h in re.finditer(r"<(h[1-6]|strong|b|summary|caption|dt|th)\b[^>]*>(.*?)</\1>", t, re.S | re.I):
        if "<a " in h.group(2).lower():
            continue
        tx = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h.group(2))).split())
        if 4 < len(tx) < 160 and re.search(r"\b(19|20)\d\d\b|oep|convocatoria", tx, re.I):
            cabs.append((h.start(), tx))
    posiciones = [c[0] for c in cabs]
    out = []
    for m in re.finditer(r"<a\b[^>]*href\s*=\s*[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", t, re.S | re.I):
        href = html.unescape(m.group(1)).strip()
        if href.startswith(("mailto:", "javascript:", "tel:")):
            continue
        texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        # contexto: texto antes del enlace (encabezado o párrafo), útil para "Primer ejercicio" sin año
        j = bisect.bisect_left(posiciones, m.start()) - 1
        ctx = cabs[j][1] if j >= 0 and m.start() - cabs[j][0] < 20000 else ""
        out.append((urllib.parse.urljoin(base, href), texto[:200], ctx))
    return (" ".join(html.unescape(titulo.group(1)).split())[:200] if titulo else ""), out


def leer(url):
    st, body = http(url, timeout=40, intentos=2, pausa=0.3, cabeceras={"Accept": "text/html,*/*;q=0.5"})
    return st, body or b""


def analizar_pagina(url, profundidad=0):
    st, body = leer(url)
    res = {"url": url, "estado": st, "leida": HOY.isoformat(), "titulo": "", "docs": [], "sub": []}
    if st != 200 or not body or body[:5] == b"%PDF-":
        return res
    titulo, links = enlaces(url, body[:3_000_000])
    res["titulo"] = titulo
    vistos = set()
    for href, texto, ctx in links:
        if href in vistos or GENERICAS.search(href):
            continue
        vistos.add(href)
        nombre = urllib.parse.unquote(href.rsplit("/", 1)[-1])
        tipo = tipo_doc(texto, nombre)
        es_doc = bool(DOC_EXT.search(href))
        if tipo and es_doc:
            res["docs"].append([href[:400], tipo, texto or nombre[:120], ctx[-120:], anio(texto + " " + ctx) or anio(nombre)])
        elif profundidad == 0 and SEGUIR.search(sin_acentos(texto.lower())) and not es_doc:
            res["sub"].append(href[:400])
    res["docs"] = res["docs"][:150]
    res["sub"] = res["sub"][:6]
    return res


def main():
    # Páginas a leer: webs del proceso citadas en las convocatorias + páginas oficiales de ejercicios anteriores
    urls = {}
    for f in BOE.glob("*.jsonl"):
        for linea in f.open(encoding="utf-8"):
            r = json.loads(linea)
            for u, tipo, _ in r.get("enlaces", []):
                if tipo in ("web_proceso", "bases_web") and not RAIZ_DOM.match(u) and not GENERICAS.search(u):
                    urls[u] = max(urls.get(u, ""), r["id"])
    ref = RAIZ / "referencia" / "webs_examenes.csv"
    semillas = []
    if ref.exists():
        with open(ref, newline="", encoding="utf-8") as fh:
            semillas = [r["url"] for r in csv.DictReader(fh)]
    hechas = {}
    if FICH.exists():
        for linea in FICH.open(encoding="utf-8"):
            try:
                r = json.loads(linea)
                hechas[r["url"]] = r
            except Exception:
                pass
    viejo = (HOY - dt.timedelta(days=14)).isoformat()
    # semillas primero; después las webs de las convocatorias más recientes
    orden = semillas + [u for u, _ in sorted(urls.items(), key=lambda x: x[1], reverse=True)]
    pend, vistos = [], set()
    for u in orden:
        if u in vistos:
            continue
        vistos.add(u)
        if u not in hechas or hechas[u]["leida"] < viejo:
            pend.append(u)
    print(f"Webs: {len(orden)} páginas conocidas ({len(semillas)} oficiales de ejercicios), {len(pend)} por leer", file=sys.stderr)
    fin = time.time() + MINUTOS * 60

    def uno(u):
        if time.time() > fin:
            return None
        try:
            r = analizar_pagina(u)
            for s in r["sub"]:
                if time.time() > fin:
                    break
                sr = analizar_pagina(s, 1)
                for d in sr["docs"]:
                    d.append(s)  # página donde está el documento
                r["docs"] += sr["docs"]
            return r
        except Exception as e:
            return {"url": u, "estado": repr(e)[:80], "leida": HOY.isoformat(), "titulo": "", "docs": [], "sub": []}

    n = 0
    with ThreadPoolExecutor(HILOS) as ex:
        for r in ex.map(uno, pend):
            if r is None:
                continue
            hechas[r["url"]] = r
            n += 1
    with FICH.open("w", encoding="utf-8") as fh:
        for r in hechas.values():
            fh.write(json.dumps(limpia_obj(r), ensure_ascii=False) + "\n")
    ok = sum(1 for r in hechas.values() if r["estado"] == 200)
    ndocs = sum(len(r["docs"]) for r in hechas.values())
    print(f"Webs: {n} leídas ahora; {ok}/{len(hechas)} responden; {ndocs} documentos enlazados", file=sys.stderr)


if __name__ == "__main__":
    main()
