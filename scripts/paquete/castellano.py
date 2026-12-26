#!/usr/bin/env python3
"""Castellano para lo que CIDO publica en catalán pero también existe en castellano.

buscaopo.es deja en catalán solo lo que únicamente existe en catalán. Este módulo dice, para cada convocatoria de CIDO que
sigue a la vista, qué título y qué enlace en castellano le tocan:
  - si cita el BOE: el anuncio del BOE (o el sumario de ese día, si no se puede saber cuál es);
  - si convoca un organismo estatal: su página de empleo en castellano;
  - si cita el DOGC, que tiene edición en castellano: solo el título; el enlace sigue siendo la ficha de CIDO (el portal del
    DOGC no permite la lectura automática, así que no se puede buscar el anuncio concreto).
Un enlace nuevo termina en «#cido-<id>»: la web lo usa para seguir emparejando documentos y fechas con la ficha de CIDO.

Los títulos se traducen con Apertium (paquetes apertium, apertium-spa-cat, cg3 y apertium-lex-tools) más las correcciones
de aquí abajo. Los puestos con nombre en inglés se dejan como están: solo cambia «1 plaça de».
"""
import html, re, subprocess, sys, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor

INICIO = re.compile(r"^\s*(?:(\d[\d.]*)\s+(plaça|places)|(Borsa de treball)(?: de (?:places|plaça))?)\s*(?:de\s+l['’]|d['’]\s*|de\s+|\s*-\s*|:\s*)", re.I)
INGLES = re.compile(r"\b(the|of|for|and|in|to|on|with|engineer(?:ing)?|research(?:er)?|student|developer|manager|officer|scientist|assistant|analyst|analysist|"
                    r"postdoctoral|postdoc|senior|junior|leader|technician|support|team|group|software|internships?|fellow(?:ships)?|position|director's|staff|lead|"
                    r"controller|developement|head|training|science|expert|editor|architect|specialist|designer|administrator|coordinator|strategist|"
                    r"modell?er|curator|promoter|grant|offer|based|emulator|opportunities)\b", re.I)
CATALAN = re.compile(r"(?i)[·ç]|\b(amb|per|dels?|als?|i|les|tècnics?|enginyers?|cap|suport|gestió|treball\w*|investigador|tècniques|recerca|projectes|sistemes|d'\w+|l'\w+)\b|ció\b|\w+(?:isme|atge|itat)\b")
# Antes de traducir: erratas y palabras que Apertium no conoce o entiende mal en este dominio
ANTES = [(r"’", "'"), (r"\bmateniment\b", "manteniment"), (r"\bmanteniment llits\b", "manteniment de lleres"), (r"\bmediterraneo\b", "Mediterrani"),
         (r"\bCap d'", "Jefe d'"), (r"\bCap de\b", "Jefe de"), (r"(?<!de )(?<!el )\bCap (?=[a-zà-ÿ])", "Jefe "), (r"\bCap (?=Secció|Departament|Servei|Unitat|Àrea)", "Jefe "),
         (r"\bEnginyaria\b", "Enginyeria"), (r"\s+", " ")]
# Después: (expresión, sustituto)
DESPUES = [
    (r"\b([Dd])elineando\b", r"\1elineante"), (r"\b([Vv])igilando\b", r"\1igilante"), (r"\b([Aa])yudando\b", r"\1yudante"),
    (r"\b(Técnico|Técnica|técnico|técnica|Grado|grado) median([oa])\b", r"\1 medi\2"), (r"\bTécnic\b", "Técnico"), (r"\bde de\b", "de"),
    (r"ció\b", "ción"), (r"\bl'(?=[Ee]scala)", "la "), (r"\bCaporals\b", "Cabos"), (r"\bGrande Canaria\b", "Gran Canaria"), (r"\bGrado Mediano\b", "Grado Medio"), (r"\bEduación\b", "Educación"),
    (r"\bFecha (Lakes?|Environtment|Environment|Scientist|Engineer)\b", r"Data \1"), (r"\bMestre\b", "Maestro"), (r"\bmestre\b", "maestro"),
    (r"\b([Bb])ioinformàtica\b", r"\1ioinformática"), (r"\b([Bb])ioinformàtic\b", r"\1ioinformático"), (r"\bmetereològiques\b", "meteorológicas"),
    (r"\bgeociències\b", "geociencias"), (r"\bInmunologia\b", "Inmunología"), (r"\b(Ciencias|Áreas|Especies|Reservas) Marines\b", r"\1 Marinas"),
    (r"\bDepartamento Quart\b", "Departamento Cuarto"), (r"\bCanals\b", "Canales"), (r"\bcanas y puertos\b", "canales y puertos"),
    (r"\bRelacionas cono las\b", "Relaciones con las"), (r"R\+D\+[Yy]\b", "R+D+i"), (r"\bPla Bolonia\b", "Plan Bolonia"), (r"\bposada en servicio\b", "puesta en servicio"),
    (r"\babres redes\b", "obras redes"), (r"\bprograma PRECIO\b", "programa PREE"), (r"\bpesqueros cerquers\b", "pesqueros cerqueros"), (r"\basedio\b", "cerco"), (r"\bEmbarcaments\b", "Embarques"),
    (r"\bForestal, Montañas\b", "Forestal, Montes"), (r"\belectrizada\b", "electrificada"), (r"\bempleo temporales\b", "empleo temporal"),
    (r"\bde ocupación\b", "de empleo"), (r"\b[Oo]cupación ([Jj])uvenil\b", r"empleo \1uvenil"), (r"\bMediterraneo\b", "Mediterráneo"),
    (r"\bal Habana\b", "en La Habana"), (r"\bEmbajada de España a\b", "Embajada de España en"), (r"\bservicio a la Embajada\b", "servicio en la Embajada"),
    (r"\burbanismo a carreteras\b", "urbanismo en carreteras"), (r"\bferroviaria a obra\b", "ferroviaria en obra"), (r"\bplazas de alumnas\b", "plazas de alumnos"),
    (r"\bObservador científicos\b", "Observadores científicos"), (r"\bpesqueros arrastradores\b", "pesqueros arrastreros"), (r"\btráficos de ámbito transfronterizos\b", "tráficos transfronterizos"),
    (r"^Personal factor de circulación\b", "Factor de circulación"), (r"\bmodelo analysist\b", "model analyst"), (r"\bPIF 2026 Callo\b", "PIF 2026 Call"),
    (r"\bEscuela Cuna\b", "Escuela Infantil"), (r"\b([Ee])scuela cuna\b", r"\1scuela infantil"), (r"\bGuirigay\b", "Guirigall"),
    (r"\bCimientos\b", "Fundamentos"), (r"\bcimientos\b", "fundamentos"), (r"\bCaporal\b", "Cabo"), (r"\bcaporal\b", "cabo"),
    (r"\bPla ([Ll]ocal|[Mm]unicipal|de)\b", r"Plan \1"), (r"\b(Plan (?:[Ll]ocal |[Mm]unicipal )?)de Ocupació(?:n|0)( Local| Municipal)?", r"\1de Empleo\2"),
    (r"R-D-y\b", "R+D+i"), (r"\bMosso (?=de |\()", "Mozo "), (r"\bSEIS\b", "SIS"), (r"\bplanxador\b", "planchador"),
    (r"\b(?:a la|de la) desechería municipal\b", "del punto limpio municipal"), (r"\bTènic\b", "Técnico"), (r"\bEnginyeri\b", "Ingeniería"),
    (r"\bpaleteria\b", "albañilería"), (r"\bPaleteria\b", "Albañilería"), (r"\bpaleta\b", "albañil"), (r"\bHoteleria\b", "Hostelería"), (r"\bhoteleria\b", "hostelería"),
    (r"\bGeodinàmica\b", "Geodinámica"), (r"\bCitotècnic\b", "Citotécnico"), (r"\bbariàtrica\b", "bariátrica"), (r"\bbiliopancreàtica\b", "biliopancreática"),
    (r"\bclavicèmbal\b", "clavicémbalo"), (r"\bFacultat\b", "Facultad"), (r"\bal làrea\b", "al área"), (r"\bmedio medio ambiente\b", "medio de medio ambiente"),
    (r"(?<!adscrito )(?<!adscrita )(?<!adscripción )(?<!apoyo )(?<!Adjunto )(?<!adjunto )\ba(?:l (?=Departamento\b)| la (?=(?:Escuela|Dirección)\b))", "@EN@"),
    (r"@EN@(?=Departamento)", "en el "), (r"@EN@", "en la "),
]
RESTOS = re.compile(r"(?i)[·ç]|\b(plaça|places|amb|tècnic\w*|enginyer\w*|treball\w*|recerca|gestió|serveis?|dels|els|convocatòria|ajuntament|oficis|borsa)\b|\w(?:ció|(?<!Bellvi)tge)\b")


def apertium(lineas):
    if not lineas:
        return []
    r = subprocess.run(["apertium", "-u", "-f", "html-noent", "cat-spa"], input="\n".join(f"<p>{html.escape(x, quote=False)}</p>" for x in lineas),
                       capture_output=True, text=True, check=True)
    out = [html.unescape(x.strip()) for x in re.findall(r"<p>(.*?)</p>", r.stdout, re.S)]
    if len(out) != len(lineas) or r.stderr.strip():  # sin cg3 o lex-tools Apertium avisa y traduce mal: mejor parar
        raise RuntimeError(f"Apertium no ha traducido bien: {len(out)} de {len(lineas)}. {r.stderr[:300]}")
    return out


def es_ingles(t):
    return len(INGLES.findall(t)) > len(CATALAN.findall(t))


def traduce(titulos):
    """Títulos en castellano, en el mismo orden."""
    piezas, pend = [], []
    for t in titulos:
        t = re.sub(r"\s+", " ", t).strip()
        m = INICIO.match(t)
        pre, resto = "", t
        if m:
            pre = "Bolsa de trabajo de " if m[3] else f"{m[1]} plaza{'s' if m[2].lower() == 'places' else ''} de "
            resto = t[m.end():]
        if es_ingles(resto):
            piezas.append((pre, resto, None))
        else:
            for a, b in ANTES:
                resto = re.sub(a, b, resto)
            piezas.append((pre, resto, len(pend))); pend.append(resto)
    tr, out = apertium(pend), []
    for pre, resto, k in piezas:
        x = resto if k is None else tr[k]
        for a, b in DESPUES if k is not None else ():
            x = re.sub(a, b, x)
        out.append((pre + (x[:1].upper() + x[1:] if pre else x)).strip())
    return out


# ---------------------------------------------------------------- enlaces
PAGINAS = [  # página de empleo del organismo en castellano, según el enlace que da CIDO
    (r"//(www\.)?bsc\.es/", "https://www.bsc.es/es/join-us/job-opportunities"),
    (r"//www\.icm\.csic\.es/", "https://www.icm.csic.es/es/ofertas-de-trabajo"),
    (r"//seleccio\.portdebarcelona\.cat/", "https://seleccio.portdebarcelona.cat/es/web/seleccio/llistat-ofertes"),
]
CON_CASTELLANO = re.compile(r"//(ineco\.epreselec\.com|www\.tragsa\.es/es/|empleo\.renfe\.com|www\.icex\.es/es/|www\.exteriores\.gob\.es/|www\.adif(altavelocidad)?\.es|"
                            r"sede\.csic\.gob\.es|sitios\.csic\.es|www\.bde\.es/wbe/es/)")


POR_ENTIDAD = [  # cuando CIDO no da la página, o la da en otro idioma
    (r"^Banco de España$", "https://www.bde.es/wbe/es/sobre-banco/trabajar-banco/"),
    (r"Tecnologías y Servicios Agrarios|Transformación Agraria", "https://www.tragsa.es/es/equipo-humano/unete-a-nuestro-equipo/ofertas-empleo-temporal/Paginas/ofertas-especificas.aspx"),
    (r"Consejo Superior de Investigaciones Científicas", "https://sede.csic.gob.es/tramites/convocatorias-de-personal"),
]
POR_TITULO = [  # convocatorias con página propia conocida
    (r"\(26/\d\dPO\)", "https://www.adif.es/w/pni26-01-personal-operativo"),
]
# Del Estado aunque la ficha no las clasifique como «estatal» (y al revés: el Ramon Llull es de la Generalitat y las Illes Balears)
ESTATALES = re.compile(r"^(Banco de España|Tribunal de Cuentas|Cortes Generales|Consejo General del Poder Judicial)$")
NO_ESTATALES = re.compile(r"Ramon Llull")


def es_estatal(entidad, ambito):
    return bool(ESTATALES.search(entidad)) or (ambito == "estatal" and not NO_ESTATALES.search(entidad))


def pagina(web, entidad=""):
    web = re.sub(r";jsessionid=[^?#]*", "", web or "")
    for patron, u in PAGINAS:
        if re.search(patron, web):
            return u
    if CON_CASTELLANO.search(web):
        return web.split("#")[0]
    return next((u for patron, u in POR_ENTIDAD if re.search(patron, entidad)), "")


def llano(t):
    return "".join(c for c in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(c) != "Mn")


VACIAS = set("de del la las los el i y a en per para d l administracion ayuntamiento ajuntament universidad universitat instituto institut municipal consorci consorcio agencia "
             "estatal ministerio general direccion nacional fundacio fundacion patronat patronato entidad publica empresarial espana sa sme mp serveis servicios barcelona".split())
_sumarios = {}


def sumario(dia):
    """[(id, departamento + título)] de personal y anuncios del BOE de ese día; [] si no se puede leer."""
    if dia not in _sumarios:
        try:
            q = urllib.request.Request(f"https://www.boe.es/datosabiertos/api/boe/sumario/{dia.replace('-', '')}", headers={"Accept": "application/xml"})
            x = urllib.request.urlopen(q, timeout=60).read().decode("utf-8")
        except Exception as e:
            print(f"BOE {dia}: {e}", file=sys.stderr); x = ""
        filas, depto = [], ""
        for m in re.finditer(r'<departamento[^>]*nombre="([^"]*)"|<item>\s*<identificador>([^<]*)</identificador>.*?<titulo>(.*?)</titulo>', x, re.S):
            if m[1] is not None:
                depto = html.unescape(m[1])
            else:
                filas.append((m[2], depto, html.unescape(m[3])))
        _sumarios[dia] = filas
    return _sumarios[dia]


def precarga(dias):
    """Baja a la vez los sumarios que harán falta."""
    with ThreadPoolExecutor(6) as x:
        list(x.map(sumario, sorted(set(dias))))


def anuncio_boe(nombres, dias):
    """Enlace al anuncio del BOE de esa entidad en los días citados; si no hay uno claro, al sumario del día."""
    claves = [k for k in ({w for w in re.findall(r"\w+", llano(n)) if len(w) > 2} - VACIAS for n in nombres) if k]
    for dia in dias:
        hay = []
        for i, depto, tit in sumario(dia):
            t = llano(tit)
            if not re.search(r"convoca|empleo publico|proceso selectivo|pruebas selectivas|proveer|provision", t) or re.search(r"licitacion|formalizacion de contratos|corrige|aprob\w+ de la oferta de empleo|aprueba la oferta", t):
                continue
            palabras = set(re.findall(r"\w+", t + " " + llano(depto)))
            if any(k <= palabras for k in claves):
                hay.append(i)
        if len(hay) == 1:
            return f"https://www.boe.es/diario_boe/txt.php?id={hay[0]}"
    return f"https://www.boe.es/boe/dias/{dias[0].replace('-', '/')}/" if dias else ""


def citas(p, boletin):
    return [c.split(":") for c in p["boletines_citados"].split("|") if c.startswith(boletin + ":") and c.count(":") > 1]


def destino(p, estatal):
    """(enlace, texto del enlace) en castellano para una convocatoria de CIDO (fila de data/), o None si solo está en catalán."""
    boe = sorted({c[2] for c in citas(p, "boe") if c[2]})
    n = p["id"].split("-")[-1]
    propia = next((u for patron, u in POR_TITULO if re.search(patron, p["titulo"])), None)
    if propia:
        return f"{propia}#cido-{n}", "Ver en la web del organismo"
    if boe:
        return f"{anuncio_boe((p['entidad_nombre'], p['organo_texto'].split(', ')[-1]), boe)}#cido-{n}", "Ver en el BOE"
    if estatal:
        u = pagina(p["url_pdf"], p["entidad_nombre"])
        return (f"{u}#cido-{n}", "Ver en la web del organismo") if u else (p["url_html"], "Ver el anuncio en CIDO")
    if citas(p, "dogc"):
        return p["url_html"], "Ver en el boletín oficial"
    return None
