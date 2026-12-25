"""Páginas de empleo propias de fundaciones, empresas públicas y otros entes instrumentales.

1. Para cada entidad con web conocida (data/fichas.csv) busca en la portada el enlace a su página de empleo
   («Trabaja con nosotros», «Empleo», «Ofertas de trabajo», «Treballa amb nosaltres»...).
2. Lee esa página y guarda los enlaces que parecen ofertas o procesos de selección, con la fecha que aparezca junto a ellos
   (si no hay, la fecha en que se vieron por primera vez).
Revisa cada web una vez por semana. Resultado: data/webs_empleo.csv y publicaciones con boletin «web».
"""
import csv, datetime as dt, hashlib, html, os, re
from pathlib import Path
from urllib.parse import urljoin, urlparse
from comun import http
from clasificar import es_empleo, NO_EMPLEO
from boletines.base import guardar_json, leer_json, agotado
from boletines.html_util import limpio

BOLETIN, CCAA = "web", ""
TIPOS = {"sociedad_mercantil", "fundacion", "consorcio", "organismo_autonomo", "agencia", "entidad_publica_empresarial",
         "entidad_derecho_publico", "organismo_publico", "autoridad_portuaria", "universidad", "institucion_estatutaria",
         "otro_ente_publico", "servicio_publico_empleo", "organismo_local", "otra_institucion_sin_lucro", "autoridad_independiente",
         "mancomunidad", "comarca", "cabildo_consell_insular", "diputacion", "servicio_de_salud"}
ENLACE_EMPLEO = re.compile(r"trabaja con nosotr|trabajar con nosotr|trabaja en |empleo|ofertas? de (?:trabajo|empleo)|bolsas? de (?:trabajo|empleo)|"
                           r"selecci[oó]n de personal|procesos? (?:de )?selec|convocatorias de personal|oposiciones|recursos humanos|"
                           r"treballa amb|ofertes de (?:treball|feina)|borsa de treball|ocupaci[oó] p[uú]blica|processos? de selecci|"
                           r"traballa con|emprego|lan[- ]?eskaintza|enplegu|careers?\b|work with us|join us|personal", re.I)
NO_ENLACE = re.compile(r"contrataci[oó]n|contratante|licitaci|subvenci|ayudas|prensa|noticias|facebook|twitter|linkedin\.com/(?!.*jobs)|"
                       r"instagram|youtube|mailto:|javascript:|\.pdf$|empleo verde|fomento del empleo|plan de empleo|servicio de empleo|"
                       r"protecci[oó]n de datos|cookies|accesibilidad|aviso legal|login|intranet|portal del empleado|personal docente e investigador", re.I)
OFERTA = re.compile(r"convocatoria|proceso (?:de )?selec|oferta|puesto|plaza|bolsa|t[eé]cnic[oa]|auxiliar|responsable|"
                    r"director[a]?\b|coordinador|administrativ|ingenier|licenciad|graduad|operari|pe[oó]n|conductor|"
                    r"selecci[oó]n|vacante|contrataci[oó]n laboral|resoluci[oó]n|lista|admitid|resultados|plantilla|"
                    r"convocat[oò]ria|lloc de treball|places?\b|borsa|praza|posto", re.I)
FECHA = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d{2})\b")
REVISION_DIAS = 7


def _uid(s):
    return hashlib.sha1(s.encode()).hexdigest()[:12]


def _anclas(txt, base):
    for m in re.finditer(r'<a\b([^>]*)>(.*?)</a>', txt, re.S | re.I):
        h = re.search(r'href\s*=\s*["\']([^"\']+)["\']', m.group(1))
        if not h:
            continue
        ti = re.search(r'title\s*=\s*["\']([^"\']*)', m.group(1))
        t = limpio(m.group(2)) or (limpio(ti.group(1)) if ti else "")
        yield urljoin(base, html.unescape(h.group(1)).strip()), t, m.start(), m.end()


def _mismo_sitio(a, b):
    ha, hb = urlparse(a).hostname or "", urlparse(b).hostname or ""
    raiz = lambda h: ".".join(h.split(".")[-2:])
    return raiz(ha) == raiz(hb)


def pagina_empleo(web):
    st, b = http(web, timeout=30, intentos=2)
    if st != 200 or not b:
        return None, f"web no responde ({st})"
    txt = b.decode("utf-8", "replace")
    mejor, punt = None, 0
    for url, t, *_ in _anclas(txt, web):
        if not url.startswith("http") or NO_ENLACE.search(f"{t} {url}"):
            continue
        s = 0
        if ENLACE_EMPLEO.search(t):
            s += 3
        if ENLACE_EMPLEO.search(urlparse(url).path.replace("-", " ").replace("_", " ")):
            s += 2
        if re.search(r"trabaja|treballa|traballa|empleo|ofertas|selecci", t, re.I):
            s += 2
        if t.lower().strip() == "personal":
            s -= 2
        if not _mismo_sitio(url, web) and not re.search(r"jobs|empleo|talent|recruit|careers|ofertas", url, re.I):
            s -= 3
        if s > punt:
            mejor, punt = url, s
    return (mejor, "enlace en portada") if punt >= 3 else (None, "sin enlace de empleo en la portada")


CIERRE = re.compile(r"</(?:li|tr|p|div|article|dd|dt|h\d)>|<a\b", re.I)


def fecha_junto(txt, i, j):
    """Fecha escrita en el mismo bloque (fila, elemento de lista, párrafo) que el enlace, la más cercana."""
    antes = txt[max(0, i - 250):i]
    cortes = list(CIERRE.finditer(antes))
    antes = antes[cortes[-1].end():] if cortes else antes
    despues = txt[j:j + 200]
    c = CIERRE.search(despues)
    despues = despues[:c.start()] if c else despues
    a = list(FECHA.finditer(antes))
    d = FECHA.search(despues)
    return a[-1] if a else d


def ofertas(url):
    st, b = http(url, timeout=30, intentos=2)
    if st != 200 or not b:
        return None
    txt = b.decode("utf-8", "replace")
    txt = re.sub(r"<(script|style|nav|header|footer)\b.*?</\1>", " ", txt, flags=re.S | re.I)
    out, vistos = [], set()
    for u, t, i, j in _anclas(txt, url):
        if len(t) < 15 or u in vistos or not u.startswith("http") or NO_EMPLEO.search(t) or NO_ENLACE.search(t):
            continue
        if not (es_empleo(t) or OFERTA.search(t)):
            continue
        if re.fullmatch(r"(?i)(ver|leer|m[aá]s|descargar|info|bases|aqu[ií]|pdf|consultar)[\w\s.]*", t):
            continue
        vistos.add(u)
        f = fecha_junto(txt, i, j)
        fecha = ""
        if f:
            try:
                fecha = dt.date(int(f.group(3)), int(f.group(2)), int(f.group(1))).isoformat()
            except ValueError:
                pass
        out.append({"titulo": t[:400], "url": u, "fecha_texto": fecha})
    return out[:200]


def recoger(cache, desde, fin):
    data = Path(os.environ.get("DATA_DIR", "data"))
    base = Path(cache) / BOLETIN
    hoy = dt.date.today()
    filas = [r for r in csv.DictReader(open(data / "fichas.csv", encoding="utf-8")) if r["web"] and r["tipo"] in TIPOS]
    filas.sort(key=lambda r: (r["tipo"] not in ("fundacion", "sociedad_mercantil", "consorcio"), r["uid"]))
    previas = {r["uid"]: leer_json(base / f"{r['uid']}.json.gz") for r in filas if (base / f"{r['uid']}.json.gz").exists()}
    filas.sort(key=lambda r: previas[r["uid"]]["revisado"] if r["uid"] in previas else "")  # las que llevan más tiempo sin revisar, antes
    for r in filas:
        if agotado(fin):
            break
        f = base / f"{r['uid']}.json.gz"
        prev = previas.get(r["uid"])
        if prev and (hoy - dt.date.fromisoformat(prev["revisado"])).days < REVISION_DIAS:
            continue
        pag, motivo = (prev["pagina"], "conocida") if prev and prev.get("pagina") else pagina_empleo(r["web"])
        items = {x["url"]: x for x in (prev or {}).get("items", [])}
        if pag:
            nuevos = ofertas(pag)
            if nuevos is None and prev and prev.get("pagina"):
                pag, motivo = pagina_empleo(r["web"])
                nuevos = ofertas(pag) if pag else None
            for x in nuevos or []:
                x0 = items.get(x["url"])
                x["visto"] = x0["visto"] if x0 else hoy.isoformat()
                items[x["url"]] = x
        guardar_json(f, {"uid": r["uid"], "nombre": r["nombre"], "tipo": r["tipo"], "web": r["web"], "pagina": pag or "",
                         "motivo": motivo, "revisado": hoy.isoformat(), "items": list(items.values())})
    resumen(cache, data)


def resumen(cache, data):
    filas = []
    for f in sorted((Path(cache) / BOLETIN).glob("*.json.gz")):
        b = leer_json(f)
        filas.append({"uid": b["uid"], "nombre": b["nombre"], "tipo": b["tipo"], "web": b["web"], "pagina_empleo": b["pagina"],
                      "deteccion": b["motivo"], "revisado": b["revisado"], "n_enlaces": len(b["items"])})
    with open(data / "webs_empleo.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, list(filas[0]) if filas else ["uid"])
        w.writeheader()
        w.writerows(filas)


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*.json.gz")):
        b = leer_json(f)
        for x in b["items"]:
            if x.get("fecha_texto") and x["fecha_texto"] < "2021-01-01":
                continue  # oferta antigua que sigue colgada en la web
            fecha = x.get("fecha_texto") or x["visto"]
            yield {"id": "WEB-" + _uid(x["url"]), "fecha": fecha, "seccion": "Página de empleo de la entidad",
                   "departamento": b["nombre"], "entidad_uid": b["uid"], "epigrafe": "", "titulo": x["titulo"],
                   "url_html": x["url"], "url_pdf": x["url"] if x["url"].lower().endswith(".pdf") else ""}
