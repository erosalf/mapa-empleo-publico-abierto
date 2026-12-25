#!/usr/bin/env python3
"""Bases, temario y solicitud de las convocatorias publicadas fuera del BOE (diarios autonómicos, BOP, CIDO, webs).

Para cada convocatoria del año pedido lee su anuncio (url_html y, si el HTML es solo una portada, el PDF), busca en el
texto las bases, el anexo de temario (y extrae sus temas), el modelo de solicitud y los enlaces que cita; si la página
enlaza documentos de bases o temario (p. ej. las fichas del CIDO), lee también los dos primeros.

Guarda una línea por convocatoria en CACHE/anuncios/<boletin>.jsonl (incremental: solo lo que falta o lo leído con una
versión anterior del analizador). construir.py y temarios/analizar.py leen esa caché.
Uso: anuncios.py CACHE DATA AÑO [minutos] [hilos] [boletines separados por comas]
"""
import csv, glob, gzip, html, io, json, os, re, shutil, subprocess, sys, threading, time, urllib.parse
from collections import defaultdict
from itertools import zip_longest
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import http, norm
from privacidad import limpia_obj
from documentos.texto import anexos, cuenta_temas, clasificar_url, limpia_url, IGNORAR
from temarios.temas import temas_de, materia, normas

VERSION = 1
BLOQUES = {"p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "article", "dd", "dt"}
ENLACE_DOC = re.compile(r"(?i)\b(bases|temari|programa|sol[·.]?licitud|solicitud|instancia|annex|anexo|convocat|anunci|edicte|edicto|"
                        r"text complet|texto [ií]ntegro|document|pdf|descarregar|descargar)")
LINEA_NUEVA = re.compile(r"^(ANEXO|ANNEX|ANEJO|AP[EÉ]NDIX?|TEMA\s+\d|BASES?\b|\d{1,3}\s*[\.\-–—:)]\s|[A-Z][a-zçñ]+\.\s*[–\-]|"
                         r"(Primera|Segunda|Tercera|Cuarta|Quinta|Sexta|S[eé]ptima|Octava|Novena|D[eé]cima|Primer|Segon|Tercer|Quart|Cinqu[eè]|Sis[eè])\b)", re.I)


class Html(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.out, self.links, self._skip, self._a = base, [], [], 0, None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "nav", "header", "footer"):
            self._skip += 1
        if tag in BLOQUES:
            self.out.append("\n")
        if tag == "a":
            h = dict(attrs).get("href") or ""
            self._a = [urllib.parse.urljoin(self.base, h.strip()), ""] if h and not h.startswith(("#", "javascript", "mailto")) else None

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "nav", "header", "footer") and self._skip:
            self._skip -= 1
        if tag in BLOQUES:
            self.out.append("\n")
        if tag == "a" and self._a:
            self.links.append((self._a[0], " ".join(self._a[1].split())))
            self._a = None

    def handle_data(self, d):
        if self._skip:
            return
        self.out.append(d)
        if self._a is not None:
            self._a[1] += d


def de_html(body, url):
    t = body.decode("utf-8", "replace")
    m = re.search(r'charset=["\']?([\w-]+)', t[:3000], re.I)
    if m and m.group(1).lower() not in ("utf-8", "utf8"):
        try:
            t = body.decode(m.group(1), "replace")
        except LookupError:
            pass
    p = Html(url)
    try:
        p.feed(t)
    except Exception:
        pass
    return "".join(p.out), p.links


def de_pdf(body):
    try:
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(body))
        return "\n".join((pg.extract_text() or "") for pg in r.pages[:80])
    except ImportError:
        pass
    except Exception:
        return ""
    if shutil.which("pdftotext"):
        try:
            return subprocess.run(["pdftotext", "-l", "80", "-", "-"], input=body, capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
        except Exception:
            return ""
    return ""


def parrafos_texto(texto):
    """Une las líneas cortadas (PDF) en párrafos y les pone una clase como las del XML del BOE."""
    ps, cur = [], ""
    for linea in texto.replace("\r", "\n").split("\n"):
        l = " ".join(linea.split())
        if not l:
            if cur:
                ps.append(cur); cur = ""
            continue
        if cur and (LINEA_NUEVA.match(l) or re.search(r"[\.:;]$", cur) or (l.isupper() and len(l) < 120) or
                    (cur.isupper() and len(cur) < 120) or (len(cur) < 60 and re.match(r"^(ANEXO|ANNEX|ANEJO)\b", cur, re.I))):
            ps.append(cur); cur = l
        else:
            cur = f"{cur} {l}" if cur else l
    if cur:
        ps.append(cur)
    out = []
    for t in ps:
        if re.match(r"^(ANEXO|ANNEX|ANEJO|AP[EÉ]NDIX?|APÉNDICE)\b", t, re.I) and len(t) < 200:
            out.append(("anexo", re.sub(r"^ANNEX", "ANEXO", t, flags=re.I)))
        elif (t.isupper() and len(t) < 160) or (len(t) < 90 and re.match(r"^(programa|temario|temari|bases|bloque|parte)\b", t, re.I)):
            out.append(("centro_redonda", t))
        else:
            out.append(("parrafo", t))
    return out


def tipo_enlace(u, t):
    """Tipo de un documento enlazado por el anuncio, por su texto y el nombre del fichero."""
    tn = norm(t + " " + urllib.parse.unquote(u.rsplit("/", 1)[-1]))
    if re.search(r"\b(temari|temario|programa)\b", tn):
        return "temario"
    if re.search(r"sol ?l?icitud|instancia|formulari|impreso", tn):
        return "solicitud"
    if re.search(r"\b(bases|convocat|edict|anunci|text complet|texto integro)\b", tn) or u.lower().endswith(".pdf"):
        return "bases"
    return ""


def analizar_texto(texto, links=()):
    ps = parrafos_texto(texto)
    tl = texto.lower()
    anx = anexos(ps)
    for a in anx:  # títulos en catalán, gallego o valenciano
        tn = norm(a[1])
        if a[2] == "otro" and re.search(r"\b(temari|programa|materies|temes)\b", tn):
            a[2] = "temario"
        elif a[2] == "otro" and re.search(r"sol ?l?icitud|instancia|model de", tn):
            a[2] = "solicitud"
    fin = anx[0][3] if anx else len(ps)
    n_bases = sum(1 for c, t in ps[:fin] if re.match(r"^(base\s+\d|(primera|segunda|tercera|cuarta|quinta|sexta|s[eé]ptima|octava|novena|d[eé]cima|"
                                                    r"primer|segon|tercer|quart|cinqu[eè]|sis[eè]|set[eè]|vuit[eè]|nov[eè]|des[eè])\b\s*[\.\-–:]|\d{1,2}\.\s+[A-ZÁÉÍÓÚ])", t, re.I))
    bases_aqui = n_bases >= 5 or any(re.match(r"^bases\b", norm(t)) for c, t in ps[:fin] if c.startswith("centro")) and len(texto) > 6000
    temas, tem = [], []
    for k, a in enumerate(anx):
        sig = anx[k + 1][3] if k + 1 < len(anx) else len(ps)
        nt = sum(1 for _, t in ps[a[3]:sig] if re.match(r"^tema\s+\d", t, re.I))
        if a[2] == "temario" or nt >= 5:
            ts = temas_de(ps, a[3] + 1, sig)
            if len(ts) >= 3:
                tem.append(a)
                for t in ts:
                    t["anexo"] = f"{a[0]} {a[1]}".strip()[:140]
                temas += ts
    if not temas:
        idx = [i for i, (c, t) in enumerate(ps) if re.match(r"^tema\s+\d", t, re.I)]
        if len(idx) >= 8:
            temas = temas_de(ps, max(0, idx[0] - 3), len(ps))
            for t in temas:
                t["anexo"] = ""
            tem = [["", "Relación de temas", "temario", idx[0]]]
    for t in temas:
        tn = norm(t["texto"])
        t["materia"], t["normas"] = materia(tn), normas(tn)
    enlaces, vistos = [], set()
    for m in re.finditer(r"(?:https?://|www\.)[^\s<>\"»«)]+", texto):
        u = limpia_url(m.group(0))
        if u.lower() in vistos or len(u) < 12 or IGNORAR.search(u):
            continue
        vistos.add(u.lower())
        ctx = " ".join(texto[max(0, m.start() - 260): m.start()].split())
        tipo = clasificar_url(u, ctx)
        if tipo:
            enlaces.append([u[:300], tipo, ctx[-140:]])
    docs = []  # enlaces de la página a documentos (bases, temario, solicitud...)
    for u, t in links:
        tn = norm(t + " " + urllib.parse.unquote(u.rsplit("/", 1)[-1]))
        if IGNORAR.search(u) or not (ENLACE_DOC.search(t) or u.lower().endswith(".pdf")):
            continue
        tipo = tipo_enlace(u, t)
        if tipo and u not in {d[0] for d in docs}:
            docs.append([u[:300], tipo, t[:140]])
    return {
        "long_texto": len(texto),
        "anexos": [a[:3] for a in anx][:30],
        "bases_aqui": bool(bases_aqui),
        "temario_aqui": bool(temas),
        "temario_anexo": (tem[0][0] + " " + tem[0][1]).strip()[:160] if tem else "",
        "n_temas": len(temas),
        "solicitud_anexo": next((f"{a[0]} {a[1]}".strip()[:160] for a in anx if a[2] == "solicitud"), ""),
        "enlaces": enlaces[:20],
        "docs": docs[:15],
        "temas": temas,
    }


TIMEOUT = float(os.environ.get("ANUNCIOS_TIMEOUT", "20"))


def leer(url):
    st, body = http(url, timeout=TIMEOUT, intentos=2)  # sedes lentas: mejor fallar pronto y volver en otra pasada
    if st != 200 or not body:
        return st, "", []
    if body[:5] == b"%PDF-":
        return st, de_pdf(body), []
    t, links = de_html(body, url)
    return st, html.unescape(t), links


def procesar(p):
    r = {"id": p["id"], "version": VERSION, "boletin": p["boletin"], "fecha": p["fecha"], "leido": time.strftime("%Y-%m-%d")}
    fuentes = []
    st, texto, links = leer(p["url_html"]) if p["url_html"] else (0, "", [])
    r["status"] = st
    if p["url_pdf"] and len(texto) < 4000:
        st2, t2, _ = leer(p["url_pdf"])
        if len(t2) > len(texto):
            texto = t2 + "\n" + texto
            fuentes.append(p["url_pdf"])
    a = analizar_texto(texto, links)
    a["fuente"] = "anuncio"
    # Si el anuncio no trae ni bases ni temario pero enlaza sus documentos, se leen (máx. 2)
    if not a["bases_aqui"] or not a["temario_aqui"]:
        for u, tipo, _ in [d for d in a["docs"] if d[1] in ("bases", "temario")][:2]:
            if u in fuentes or u == p["url_html"]:
                continue
            _, t3, l3 = leer(u)
            if len(t3) < 1500:
                continue
            b = analizar_texto(t3, l3)
            if b["bases_aqui"] and not a["bases_aqui"]:
                a["bases_aqui"], a["bases_url"] = True, u
            if b["temario_aqui"] and not a["temario_aqui"]:
                a.update({k: b[k] for k in ("temario_aqui", "temario_anexo", "n_temas", "temas")}); a["temario_url"] = u
            if b["solicitud_anexo"] and not a["solicitud_anexo"]:
                a["solicitud_anexo"], a["solicitud_url"] = b["solicitud_anexo"], u
            a["enlaces"] += [e for e in b["enlaces"] if e[0] not in {x[0] for x in a["enlaces"]}][:10]
    r.update(a)
    return r


def main():
    cache, data, anio = Path(sys.argv[1]) / "anuncios", Path(sys.argv[2]), sys.argv[3]
    minutos = float(sys.argv[4]) if len(sys.argv) > 4 else 60
    hilos = int(sys.argv[5]) if len(sys.argv) > 5 else 8
    solo = set(sys.argv[6].split(",")) if len(sys.argv) > 6 and sys.argv[6] else None
    cache.mkdir(parents=True, exist_ok=True)
    pend = []
    for f in sorted(glob.glob(str(data / "publicaciones" / f"*-{anio}.csv"))):
        if Path(f).name.startswith("boe-"):
            continue
        with open(f, newline="", encoding="utf-8") as fh:
            for p in csv.DictReader(fh):
                if p["tipo_acto"] == "convocatoria" and p["proceso"] != "provision_puestos" and (not solo or p["boletin"] in solo):
                    pend.append(p)
    hechos, en_cache = {}, set()
    for f in cache.glob("*.jsonl"):
        for linea in f.open(encoding="utf-8"):
            try:
                r = json.loads(linea)
            except ValueError:
                continue
            en_cache.add(r["id"])
            if r.get("version") == VERSION and r.get("status") == 200:
                hechos[r["id"]] = 1
    # Leídos en otro ordenador: no están en esta caché, pero sus documentos ya están publicados y se conservan
    publicados = set()
    ruta = data / "documentos" / "documentos.csv.gz"
    if ruta.exists():
        with gzip.open(ruta, "rt", encoding="utf-8", newline="") as fh:
            publicados = {r["convocatoria"] for r in csv.DictReader(fh) if r["confianza"] != "pendiente_analizar"} - en_cache
    pend = [p for p in pend if p["id"] not in hechos and p["id"] not in publicados]
    # Intercalados por boletín (lo más reciente primero dentro de cada uno) para que una fuente lenta no ocupe todos los hilos
    por_bol = defaultdict(list)
    for p in sorted(pend, key=lambda p: p["fecha"], reverse=True):
        por_bol[p["boletin"]].append(p)
    pend = [p for grupo in zip_longest(*por_bol.values()) for p in grupo if p is not None]
    print(f"Anuncios {anio}: {len(hechos)} ya leídos, {len(publicados)} ya publicados, {len(pend)} pendientes", file=sys.stderr)
    fin = time.time() + minutos * 60
    lock, cont, abiertos = threading.Lock(), {"ok": 0, "temario": 0, "bases": 0, "err": 0}, {}

    def uno(p):
        if time.time() > fin:
            return
        try:
            r = procesar(p)
        except Exception as e:
            r = {"id": p["id"], "version": VERSION, "boletin": p["boletin"], "status": 0, "error": repr(e)[:200]}
        with lock:
            b = r["boletin"] or "otros"
            if b not in abiertos:
                abiertos[b] = (cache / f"{b}.jsonl").open("a", encoding="utf-8")
            abiertos[b].write(json.dumps(limpia_obj(r), ensure_ascii=False) + "\n")
            cont["ok" if r.get("status") == 200 else "err"] += 1
            cont["temario"] += 1 if r.get("temario_aqui") else 0
            cont["bases"] += 1 if r.get("bases_aqui") else 0
            n = cont["ok"] + cont["err"]
            if n % 200 == 0:
                print(f"  {n}/{len(pend)} {cont}", file=sys.stderr, flush=True)
                for fh in abiertos.values():
                    fh.flush()

    with ThreadPoolExecutor(hilos) as ex:
        list(ex.map(uno, pend))
    for fh in abiertos.values():
        fh.close()
    print(f"Hecho: {cont}", file=sys.stderr)


if __name__ == "__main__":
    main()
