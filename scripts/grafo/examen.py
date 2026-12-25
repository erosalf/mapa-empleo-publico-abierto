"""Estructura del examen según las bases (BOE) y peso de cada tema del temario en la nota.

Para cada convocatoria del BOE con temario:
  1. Parte las bases en pruebas/ejercicios («Primer ejercicio», «6.1.2 Segunda prueba (de conocimientos)»…).
  2. De cada uno saca: tipo (test, desarrollo, práctico, física, psicotécnico, idioma, médico, entrevista,
     ortografía, méritos), puntuación máxima, si es «apto/no apto», si es eliminatorio, cuántas preguntas
     tiene y qué parte del temario cubre (todo, bloques, temas «1 a 20», parte general/específica).
  3. Busca cómo se forma la nota de la oposición («vendrá determinada por la suma de…», «por la
     puntuación obtenida en la segunda prueba»).
  4. Reparte la nota entre los temas: cada ejercicio que puntúa vale su máximo sobre el total; dentro de él,
     si las bases dicen cuántas preguntas van por bloque se usa eso, si no se reparte igual entre los temas
     que cubre. Un tema que no entra en ningún ejercicio que puntúe queda con peso 0 («sin peso»).

Entrada: data/temarios/{temarios.csv, temas.csv.gz}, textos del BOE en .cache-local/boe_xml/<id>.xml
  (se descargan si faltan).
Salida en data/grafo/:
  examen.csv       convocatoria, orden, titulo, tipo, max, apto, eliminatorio, preguntas, cubre, cuenta_en_nota, peso
  tema_peso.csv.gz temario, i (orden del tema en el temario: la numeración se repite entre bloques), n, peso (0-1 de la nota de oposición), fuente (bases|estimado|sin_peso|sin_bases)
  examen_resumen.json
Uso: python3 scripts/grafo/examen.py [ID ...]   (con IDs: imprime el análisis de esas convocatorias)
"""
import csv, gzip, json, re, sys, time, unicodedata, urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
XMLS = RAIZ / ".cache-local/boe_xml"
DATOS = RAIZ / "data/grafo"
UA = "mapa-empleo-publico/0.3 (catalogo de empleo publico; datos abiertos)"

ORD = r"(primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|sext[oa]|s[eé]ptim[oa]|octav[oa]|[uú]nic[oa])"
CABECERA = re.compile(
    rf"^(?:[\dIVX]+(?:\.\d+)*\.?[a-z]?\)?\s*)?(?:{ORD}\s+(ejercicio|prueba|parte)|(ejercicio|prueba)\s+{ORD}|(ejercicio|prueba)\s+(n[uú]mero\s+)?\d+)\b",
    re.I)
SUBEJ = re.compile(r"^(?:\d+(?:\.\d+)+\.?)?([a-h])\)\s+\S", re.I)
NUMS = {"cero": 0, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9,
        "diez": 10, "doce": 12, "quince": 15, "veinte": 20, "veinticinco": 25, "treinta": 30, "cuarenta": 40,
        "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100}
NUM = r"(\d+(?:[.,]\d+)?|" + "|".join(sorted(NUMS, key=len, reverse=True)) + r")"
MAXIMO = [re.compile(p, re.I) for p in (
    rf"(?:calificar[aá]n?|valorar[aá]n?|puntuar[aá]n?|calificad[oa]s?|valorad[oa]s?|puntuaci[oó]n|calificaci[oó]n)\w*\s+(?:\w+\s+){{0,4}}?de\s+(?:0|cero)\s+(?:a|hasta)\s+{NUM}\s+puntos",
    rf"(?:m[aá]xim[oa]|hasta un m[aá]ximo)\s+de\s+{NUM}\s+puntos",
    rf"m[aá]xim[oa][^.]{{0,50}}?\bde\s+{NUM}\s+puntos",
    rf"{NUM}\s+puntos\s+como\s+m[aá]ximo",
    rf"\(?{NUM}\s+puntos\s+totales",
    rf"total\s+de\s+{NUM}\s+puntos",
)]
PREGUNTAS = re.compile(rf"\b{NUM}\s+preguntas", re.I)
TIPOS = [
    ("meritos", r"concurso de m[eé]ritos|fase de concurso|valoraci[oó]n de m[eé]ritos"),
    ("medico", r"reconocimiento m[eé]dico|cuadro m[eé]dico"),
    ("fisica", r"aptitud f[ií]sica|pruebas? f[ií]sicas?|ejercicios f[ií]sicos|nataci[oó]n|carrera de \d"),
    ("psicotecnico", r"psicot[eé]cnic|aptitudes intelectuales|personalidad|entrevista personal|entrevista profesional"),
    ("idioma", r"idioma|lengua extranjera|ingl[eé]s|franc[eé]s|alem[aá]n|conocimiento de la lengua (catalana|vasca|gallega)"),
    ("ortografia", r"ortogr[aá]fic|ortograf[ií]a"),
    ("practico", r"supuestos? pr[aá]ctico|caso pr[aá]ctico|ejercicio pr[aá]ctico|prueba pr[aá]ctica|resoluci[oó]n de (uno o varios )?supuesto"),
    ("test", r"cuestionario|preguntas (con|tipo test)|respuestas? alternativas|tipo test"),
    ("desarrollo", r"desarrollar por escrito|desarrollo por escrito|exposici[oó]n (oral|por escrito)|tema[s]? extra[ií]do|redacci[oó]n de un tema|desarrollo de (un|dos|tres) tema"),
]
TIPOS_RE = [(k, re.compile(p, re.I)) for k, p in TIPOS]
SIN_TEMARIO = {"fisica", "medico", "psicotecnico", "idioma", "ortografia", "meritos"}
ROMANOS = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10}


def plano(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", (s or "").lower()) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s)


def numero(x):
    x = x.lower()
    if x in NUMS:
        return float(NUMS[x])
    try:
        return float(x.replace(",", "."))
    except ValueError:
        return None


def bajar(bid):
    f = XMLS / f"{bid}.xml"
    if f.exists() and f.stat().st_size > 500:
        return f.read_bytes()
    XMLS.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(f"https://www.boe.es/diario_boe/xml.php?id={bid}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
    f.write_bytes(b)
    time.sleep(0.3)
    return b


def parrafos(xml_bytes):
    root = ET.fromstring(xml_bytes)
    tx = root.find("texto")
    out = []
    if tx is None:
        return out
    for el in tx.iter():
        if el.tag in ("p", "td"):
            t = " ".join(" ".join(el.itertext()).split())
            if t:
                out.append(t)
    return out


def corte_temario(ps):
    """Índice del primer párrafo de anexos: las bases van antes."""
    for i, t in enumerate(ps):
        if re.match(r"^anexo\b", t, re.I) and i > 10:
            return i
    return len(ps)


NUMERADO = re.compile(r"^(\d+(?:\.\d+)*)\.?\s")
TEMA_LINEA = re.compile(r"^(?:tema\s+)?\d{1,3}\s*[.\-–—:)]\s", re.I)
CONTENIDO = re.compile(r"consist|calific|puntos|preguntas|cuestionario|valorar|ejercicio[s]? (f[ií]sico|pr[aá]ctico)|apto|supuesto", re.I)


def unidades(ps):
    """Pruebas/ejercicios: [(titulo, texto)] en el orden de las bases (incluido el anexo que describe el
    proceso selectivo, como hace la AGE). Se saltan las líneas del temario («Tema 12. …»)."""
    cab = [i for i, t in enumerate(ps) if len(t) < 700 and CABECERA.match(t) and not TEMA_LINEA.match(t)]
    out = []
    for k, i in enumerate(cab):
        num = NUMERADO.match(ps[i])
        lim = cab[k + 1] if k + 1 < len(cab) else len(ps)
        j = i + 1
        while j < lim and j < i + 30:
            t = ps[j]
            if re.match(r"^anexo\b", t, re.I):
                break
            m = NUMERADO.match(t)
            if m and not (num and m.group(1).startswith(num.group(1))) and not re.match(r"^\d+(\.\d+)*\.?[a-h]\)", t):
                break
            if TEMA_LINEA.match(t) and not num:
                break
            j += 1
        texto = " ".join(ps[i:j])
        if not CONTENIDO.search(texto) and clave(ps[i])[0] not in ("ejercicio", "prueba", "parte"):
            continue
        out.append((ps[i][:160], texto[:6000]))
    return agrupar(out)


ORDINALES = {"primer": 1, "primero": 1, "primera": 1, "segundo": 2, "segunda": 2, "tercer": 3, "tercero": 3, "tercera": 3,
             "cuarto": 4, "cuarta": 4, "quinto": 5, "quinta": 5, "sexto": 6, "sexta": 6, "septimo": 7, "septima": 7,
             "octavo": 8, "octava": 8, "unico": 1, "unica": 1}


def clave(titulo):
    """(clase, ordinal): clase = ejercicio|prueba|parte; ordinal 1, 2, 3…"""
    t = plano(titulo)
    m = re.search(r"\b(\w+)\s+(ejercicio|prueba|parte)\b|\b(ejercicio|prueba)\s+(\w+)", t)
    if not m:
        return ("otro", 0)
    if m.group(1):
        return (m.group(2), ORDINALES.get(m.group(1), 0))
    w = m.group(4)
    return (m.group(3), ORDINALES.get(w, int(w) if w.isdigit() else 0))


def agrupar(out):
    """Une las menciones de un mismo ejercicio (la AGE lo describe en un apartado y lo califica en otro) y mete
    las «partes» dentro del ejercicio o prueba que las precede."""
    res, por_clave, actual, partes = [], {}, None, {}
    for t, x in out:
        cl, n = clave(t)
        if cl == "parte":
            if n in partes:  # segunda mención de la misma parte (p. ej. en «Calificación de los ejercicios»)
                partes[n].append(x)
                continue
            if actual is not None:
                partes[n] = actual["partes_l"].setdefault(n, [])
                partes[n].append(x)
                continue
        k = (cl, n) if n else (cl, n, plano(t)[:60])
        if re.search(r"plaza\s+n[uú]m", t, re.I):
            k = k + (plano(t)[:80],)
        if k in por_clave:
            u = por_clave[k]
            u["texto"] += " " + x
        else:
            u = {"titulo": t, "texto": x, "partes_l": {}}
            por_clave[k] = u
            res.append(u)
        if cl == "parte":
            partes[n] = [u["texto"]]
        if cl in ("ejercicio", "prueba"):
            actual = u
    for u in res:
        u["partes"] = [" ".join(v) for v in u["partes_l"].values()]
    final = []
    for u in res:
        x = u["texto"]
        if u["partes"]:
            x += " " + " ".join(u["partes"])
            if maximo_de(u["texto"]) is None:
                suma = sum(v for v in (maximo_de(pp) for pp in u["partes"]) if v)
                if suma:
                    x += f" [máximo de {suma:g} puntos por suma de partes]"
        final.append((u["titulo"], x[:12000]))
    return final


ORD_RE = r"(primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|sext[oa])"


def ordinales_en(frag):
    return [ORDINALES[w] for w in re.findall(ORD_RE, frag) if w in ORDINALES]


def maximos_globales(ps):
    """{ordinal: máximo} de frases sueltas: «El segundo, tercer y cuarto ejercicios se calificarán de 0 a 100 puntos»."""
    out = {}
    for t in ps:
        if TEMA_LINEA.match(t):
            continue
        for m in re.finditer(rf"\b(?:el|la|los|las)\s+((?:{ORD_RE}(?:\s*,\s*|\s+y\s+|\s+))+)(?:ejercicios?|pruebas?)\s+(?:\w+\s+){{0,3}}?(?:se\s+)?(?:calificar|valorar|puntuar)\w*\s+(?:\w+\s+){{0,3}}?de\s+(?:0|cero)\s+a\s+{NUM}\s+puntos", plano(t)):
            v = numero(m.group(m.lastindex))
            for o in ordinales_en(m.group(1)):
                out.setdefault(o, v)
    return out


def ponderacion(ps):
    """{ordinal: parte} si las bases dan la ponderación («primer ejercicio (20 %), segundo (35 %)…»)."""
    for t in ps:
        tp = plano(t)
        if not re.search(r"ponderad|ponderacion|porcentaje", tp):
            continue
        pares = re.findall(rf"{ORD_RE}\s*(?:ejercicio|prueba)?\s*(?:\(|:|,)?\s*(\d{{1,3}}(?:[.,]\d+)?)\s*(?:%|por ciento)", tp)
        if len(pares) >= 2:
            d = {}
            for w, v in pares:
                if w in ORDINALES:
                    d[ORDINALES[w]] = float(v.replace(",", "."))
            if 95 <= sum(d.values()) <= 105:
                return {k: v / sum(d.values()) for k, v in d.items()}
    return {}


def unico(ps):
    """Bases con un solo ejercicio descrito en prosa («La fase de oposición consta de un ejercicio único…»)."""
    for i, t in enumerate(ps):
        if TEMA_LINEA.match(t):
            continue
        if re.search(r"(ejercicio|prueba) (unic|teorico)|un (unico|solo) ejercicio|consistira en (la contestacion|contestar|un cuestionario)", plano(t)):
            texto = " ".join(ps[i:i + 12])
            if CONTENIDO.search(texto):
                return [("Ejercicio único", texto[:6000])]
    return []


def tipo_de(titulo, texto):
    tt = plano(titulo)
    if re.search(r"\(de conocimientos\)|prueba de conocimientos", tt):
        return "conocimientos"
    for k, rx in TIPOS_RE:
        if rx.search(tt):
            return k
    tx = plano(texto[:1500])
    for k, rx in TIPOS_RE:
        if rx.search(tx):
            return k
    return "otro"


def maximo_de(texto):
    """Máximo del ejercicio: el mayor valor «de 0 a N»/«máximo de N puntos» que se lee en él."""
    vals = []
    for rx in MAXIMO:
        for m in rx.finditer(texto):
            v = numero(m.group(1))
            if v and 0 < v <= 200:
                vals.append(v)
    return max(vals) if vals else None


def cubre_de(texto):
    """Qué parte del temario: 'todo', 'bloques:1|2', 'temas:1-20', 'parte:general|especifica', ''."""
    t = plano(texto)
    if not re.search(r"temario|programa|anexo [ivx]+|materias|bloque|temas?\b", t):
        return ""
    for w, n in ORDINALES.items():
        t = re.sub(rf"(bloques?\s+(?:(?:[ivx]+|\d+)\s*(?:,|y|e|a)\s*)*){w}\b", rf"\g<1>{n}", t)
        t = re.sub(rf"(bloques?\s+(?:(?:[ivx]+|\d+)\s*(?:,|y|e|a)\s*)*){w}\b", rf"\g<1>{n}", t)
    m = re.findall(r"bloques?\s+((?:[ivx]+|\d+)(?:\s*(?:,|y|e|a)\s*(?:[ivx]+|\d+))*)", t)
    if m:
        nums = set()
        for g in m:
            partes = re.findall(r"[ivx]+|\d+", g)
            vals = [ROMANOS.get(p, int(p) if p.isdigit() else 0) for p in partes]
            if " a " in g and len(vals) == 2:
                nums.update(range(vals[0], vals[1] + 1))
            else:
                nums.update(vals)
        nums.discard(0)
        if nums:
            return "bloques:" + "|".join(str(n) for n in sorted(nums))
    m = re.search(r"temas?\s+(?:del\s+)?(\d+)\s+(?:a|al)\s+(?:el\s+)?(\d+)", t)
    if m:
        return f"temas:{m.group(1)}-{m.group(2)}"
    m = re.search(r"(?:parte|materias|temario|bloque)\s+(general|comun|comunes|especifica|especificas|especial)", t)
    if m:
        return "parte:" + ("general" if m.group(1).startswith(("general", "comun")) else "especifica")
    return "todo"


def nota_final(ps, unid):
    """Qué unidades entran en la nota de oposición (índices) o None si no se dice."""
    txt = " ".join(p for p in ps if not TEMA_LINEA.match(p) and re.search(r"calificaci[oó]n (final|total|definitiva)|puntuaci[oó]n (final|total)", p, re.I))
    t = plano(txt)
    m = re.search(r"(?:fase de oposicion|oposicion)[^.]{0,80}?(?:vendra determinada|sera|se obtendra|resultara)[^.]{0,40}?por la (?:puntuacion|calificacion) obtenida en (?:la|el) ([a-z]+ (?:prueba|ejercicio))", t)
    if m and "suma" not in m.group(0):
        objetivo = m.group(1)
        idx = [i for i, (ti, _) in enumerate(unid) if objetivo.split()[0][:5] in plano(ti) and objetivo.split()[1] in plano(ti)]
        if idx:
            return idx, "solo " + objetivo
    m = re.search(r"suma de (?:las )?(?:puntuaciones|calificaciones)[^.]{0,200}", t)
    if m:
        frag = m.group(0)
        idx = []
        for i, (ti, x) in enumerate(unid):
            tp = tipo_de(ti, x)
            if (tp in ("test", "desarrollo", "practico", "conocimientos") and re.search(r"conocimientos|ejercicios|pruebas", frag)) or \
                    (tp == "otro" and re.search(r"ejercicios", frag)) or \
                    (tp == "fisica" and "fisica" in frag) or (tp == "idioma" and "idioma" in frag) or \
                    (tp == "psicotecnico" and "psicotecnic" in frag) or (tp == "ortografia" and "ortograf" in frag):
                idx.append(i)
        if idx and re.search(r"conocimientos|fisica|idioma|psicotecnic", frag):
            return idx, "suma: " + frag[:120]
    return None, ""


REPARTO = re.compile(
    rf"\b{NUM}\s+(?:preguntas\s+)?(?:\w+\s+){{0,5}}?(?:materias|parte|bloque|temas|temario)\s+(comunes|comun|generales|general|especificas|especifica|especial|[ivx]+\b|\d+\b)",
    re.I)


def reparto_preguntas(texto):
    """[(cubre, n_preguntas)] si las bases reparten las preguntas por parte o bloque («25 corresponderán a las
    Materias comunes y 75 a las Materias específicas»)."""
    t = plano(texto)
    out = {}
    for m in REPARTO.finditer(t):
        n = numero(m.group(1))
        g = m.group(2)
        if not n or n > 300:
            continue
        if g.startswith(("comun", "general")):
            k = "parte:general"
        elif g.startswith(("especific", "especial")):
            k = "parte:especifica"
        else:
            v = ROMANOS.get(g) or (int(g) if g.isdigit() else 0)
            if not v:
                continue
            k = f"bloques:{v}"
        out.setdefault(k, n)
    return list(out.items()) if len(out) >= 2 else []


def plaza_de(titulo):
    m = re.search(r"plaza\s+n[uú]m(?:ero)?\.?\s*(\d+)", titulo, re.I)
    return int(m.group(1)) if m else None


def temas_en(cubre, temas):
    """Subconjunto de temas [(n, bloque)] que cubre un ejercicio."""
    if not cubre or cubre == "todo":
        return [t for t in temas]
    tipo, _, v = cubre.partition(":")
    if tipo == "temas":
        a, b = (int(x) for x in v.split("-"))
        return [t for t in temas if a <= t[3] <= b]
    bloques = []
    for t in temas:
        if t[1] not in bloques:
            bloques.append(t[1])
    if tipo == "bloques":
        quiero = {int(x) for x in v.split("|")}
        sel = []
        for k, bl in enumerate(bloques, 1):
            bp = plano(bl)
            m = re.search(r"\b(?:bloque|parte|modulo|grupo)\s+([ivx]+|\d+)\b", bp)
            nb = (ROMANOS.get(m.group(1)) or (int(m.group(1)) if m.group(1).isdigit() else None)) if m else k
            if nb in quiero:
                sel.append(bl)
        return [t for t in temas if t[1] in sel] or temas
    if tipo == "parte":
        clave = ("general", "comun") if v == "general" else ("especific", "especial")
        sel = [bl for bl in bloques if any(c in plano(bl) for c in clave)]
        if sel:
            return [t for t in temas if t[1] in sel]
        otra = ("especific", "especial") if v == "general" else ("general", "comun")
        contrario = [bl for bl in bloques if any(c in plano(bl) for c in otra)]
        if contrario and len(contrario) < len(bloques):
            return [t for t in temas if t[1] not in contrario]
        # bloques sin «común/específica» en el nombre: se usa la materia del tema (común = Constitución,
        # procedimiento, empleo público…; específica = el resto)
        # (por bloque: un bloque es común si la mayoría de sus temas lo son)
        gen = {bl for bl in bloques
               if sum(1 for t in temas if t[1] == bl and t[2] and t[2] != "especifica") * 2 > sum(1 for t in temas if t[1] == bl)}
        comunes = [t for t in temas if t[1] in gen] if 0 < len(gen) < len(bloques) else [t for t in temas if t[2] and t[2] != "especifica"]
        if v == "general":
            return comunes or temas
        return [t for t in temas if t not in comunes] or temas
    return temas


def analizar(bid, temarios_conv, temas_por_temario):
    ps = parrafos(bajar(bid))
    unid = unidades(ps) or unico(ps)
    filas = []
    for k, (ti, x) in enumerate(unid, 1):
        tp = tipo_de(ti, x)
        mx = maximo_de(x)
        apto = bool(re.search(r"\bapto\b|\bapta\b|no apto", x, re.I)) and mx is None
        elim = bool(re.search(r"eliminatori|quedar[aá]n? exclu|ser[aá]n? exclu|no superen|para superarl", x, re.I))
        pr = PREGUNTAS.search(x)
        filas.append({"convocatoria": bid, "orden": k, "titulo": ti, "tipo": tp, "max": mx or "", "apto": "si" if apto else "",
                      "eliminatorio": "si" if elim else "", "preguntas": int(numero(pr.group(1)) or 0) if pr else "",
                      "cubre": "" if tp in SIN_TEMARIO else cubre_de(x),
                      "_reparto": [] if tp in SIN_TEMARIO else reparto_preguntas(x)})
    glob = maximos_globales(ps)
    for f in filas:
        cl, n = clave(f["titulo"])
        if f["max"] == "" and cl in ("ejercicio", "prueba") and n in glob and f["apto"] != "si":
            f["max"] = glob[n]
    pond = ponderacion(ps)
    idx, como = nota_final(ps, unid)
    for i, f in enumerate(filas):
        cuenta = (i in idx) if idx is not None else (
            f["apto"] != "si" and f["tipo"] not in ("medico",) and (f["max"] != "" or f["tipo"] in ("test", "desarrollo", "practico", "conocimientos")))
        f["cuenta_en_nota"] = "si" if cuenta else ""
    total = sum(float(f["max"]) for f in filas if f["cuenta_en_nota"] and f["max"] != "")
    # ejercicios que cuentan pero sin máximo leído: se les supone el mismo que la media del resto
    sin_max = [f for f in filas if f["cuenta_en_nota"] and f["max"] == ""]
    con_max = [float(f["max"]) for f in filas if f["cuenta_en_nota"] and f["max"] != ""]
    media = sum(con_max) / len(con_max) if con_max else 10.0
    total += media * len(sin_max)
    for f in filas:
        f["peso"] = round(((float(f["max"]) if f["max"] != "" else media) / total), 4) if f["cuenta_en_nota"] and total else 0.0
    if pond:
        como = "ponderación de las bases"
        for f in filas:
            cl, n = clave(f["titulo"])
            f["_pond"] = pond.get(n) if cl in ("ejercicio", "prueba") else None
            f["cuenta_en_nota"] = "si" if f["_pond"] else ""
            f["peso"] = round(f["_pond"], 4) if f["_pond"] else 0.0
    # peso de cada tema, temario a temario (un ejercicio de «Plaza núm. 2» solo vale para el temario #2)
    pesos = {}
    for tem in temarios_conv:
        temas = temas_por_temario.get(tem, [])
        sufijo = int(tem.split("#")[1]) if "#" in tem and tem.split("#")[1].isdigit() else None
        aplica = [f for f in filas if f["cuenta_en_nota"] and (plaza_de(f["titulo"]) in (None, sufijo) or sufijo is None)]
        tot = sum(float(f["max"]) if f["max"] != "" else media for f in aplica) or 1.0
        if pond:
            tot = sum(f["_pond"] for f in aplica) or 1.0
        p = defaultdict(float)
        fuente = "bases"
        cubierto = False
        for f in aplica:
            w = (f["_pond"] if pond else (float(f["max"]) if f["max"] != "" else media)) / tot
            if f["tipo"] in SIN_TEMARIO:
                continue
            reparto = f.get("_reparto") or []
            cubre = f["cubre"] or ("parte:especifica" if f["tipo"] == "practico" else "")
            if not cubre and not reparto:
                continue
            grupos = reparto or [(cubre, 1.0)]
            suma = sum(n for _, n in grupos)
            for c, n in grupos:
                sel = temas_en(c, temas)
                if not sel:
                    continue
                cubierto = True
                for t in sel:
                    p[t[0]] += w * (n / suma) / len(sel)
            if not reparto or (f["max"] == "" and not pond):
                fuente = "estimado"
        if not filas or not cubierto:
            pesos[tem] = {t[0]: (None, "sin_bases") for t in temas}
        else:
            pesos[tem] = {t[0]: (round(p.get(t[0], 0.0), 6), (fuente if p.get(t[0]) else "sin_peso")) for t in temas}
    return filas, como, pesos


def cargar_temas():
    temarios_de = defaultdict(list)
    with open(RAIZ / "data/temarios/temarios.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            temarios_de[r["convocatoria"]].append(r["temario"])
    temas = defaultdict(list)
    with gzip.open(RAIZ / "data/temarios/temas.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            temas[r["temario"]].append((len(temas[r["temario"]]) + 1, r["bloque"], r["materia"], int(r["n"])))
    return temarios_de, temas


def main(ids):
    temarios_de, temas = cargar_temas()
    if ids:
        for bid in ids:
            filas, como, pesos = analizar(bid, temarios_de.get(bid, [bid]), temas)
            print(f"== {bid}  nota: {como or '(no dicho: suma de lo que puntúa)'}")
            for f in filas:
                print(f"  {f['orden']}. [{f['tipo']}] max={f['max']} apto={f['apto']} elim={f['eliminatorio']} "
                      f"preg={f['preguntas']} cubre={f['cubre']} rep={f['_reparto']} cuenta={f['cuenta_en_nota']} peso={f['peso']}  | {f['titulo'][:70]}")
            for tem, ps in pesos.items():
                tot = sum(v for v, _ in ps.values() if v)
                print(f"  {tem}: {len(ps)} temas, peso temario {tot:.2f}, fuentes {sorted({s for _, s in ps.values()})}")
        return
    convs = sorted(c for c in temarios_de if c.startswith("BOE-A-"))
    DATOS.mkdir(parents=True, exist_ok=True)
    res = {"convocatorias": 0, "con_estructura": 0, "con_peso": 0, "temas": 0, "temas_sin_peso": 0, "errores": 0}
    with open(DATOS / "examen.csv", "w", encoding="utf-8", newline="") as fe, \
            gzip.open(DATOS / "tema_peso.csv.gz", "wt", encoding="utf-8", newline="") as ft:
        we = csv.DictWriter(fe, ["convocatoria", "orden", "titulo", "tipo", "max", "apto", "eliminatorio", "preguntas",
                                 "cubre", "reparto", "cuenta_en_nota", "peso"])
        we.writeheader()
        wt = csv.writer(ft)
        wt.writerow(["temario", "i", "n", "peso", "fuente"])
        for k, bid in enumerate(convs, 1):
            res["convocatorias"] += 1
            try:
                filas, como, pesos = analizar(bid, temarios_de[bid], temas)
            except Exception as e:
                res["errores"] += 1
                print(f"  {bid}: {e}", file=sys.stderr)
                continue
            if filas:
                res["con_estructura"] += 1
            for f in filas:
                f.pop("_pond", None)
                f["reparto"] = "|".join(f"{c}={int(n)}" for c, n in f.pop("_reparto"))
            we.writerows(filas)
            alguno = False
            for tem, ps in pesos.items():
                num = {t[0]: t[3] for t in temas[tem]}
                for i, (v, fuente) in sorted(ps.items()):
                    wt.writerow([tem, i, num.get(i, ""), "" if v is None else v, fuente])
                    res["temas"] += 1
                    res["temas_sin_peso"] += fuente == "sin_peso"
                    alguno = alguno or fuente in ("estimado", "bases")
            res["con_peso"] += alguno
            if k % 200 == 0:
                print(f"  {k}/{len(convs)}", file=sys.stderr)
    (DATOS / "examen_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
