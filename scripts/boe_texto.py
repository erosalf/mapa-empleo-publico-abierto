"""Extracción de datos de una disposición del BOE (XML de xml.php?id=...): boletines citados, plazas, sistema..."""
import re, xml.etree.ElementTree as ET
from pathlib import Path
from comun import norm, leer_csv, RAIZ

NUM = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
       "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17,
       "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiun": 21, "veintiuna": 21, "veintiuno": 21, "veintidos": 22, "veintitres": 23,
       "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
       "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100,
       **{p + g: 100 * k for k, p in enumerate(("dosc", "tresc", "cuatroc", "quin", "seisc", "setec", "ochoc", "novec"), 2) for g in ("ientos", "ientas")}}
_LETRA = "(?:" + "|".join(sorted(NUM, key=len, reverse=True)) + ")"
# Números con cifras o con letra, enteros: «sesenta y siete», «ciento ocho», «dieciséis» (antes se leía solo la última palabra)
NUMERO = r"\d{1,3}(?:\.\d{3})+|\d{1,4}|" + _LETRA + r"(?:\s+(?:y\s+)?" + _LETRA + r")*"
_TILDES = str.maketrans("áéíóú", "aeiou")

_BOL = None


def boletines():
    global _BOL
    if _BOL is None:
        filas = leer_csv(RAIZ / "referencia" / "boletines.csv")
        alias = {}
        for b in filas:
            if b["id"] == "boe":
                continue
            for a in b["alias"].split("|"):
                if a:
                    alias[a] = b["id"]
        patron = re.compile(r"\b(" + "|".join(sorted(map(re.escape, alias), key=len, reverse=True)) + r")\b")
        _BOL = (alias, patron)
    return _BOL


def citas_boletin(texto_norm):
    """[(boletin_id, numero, fecha_texto)] citados en un texto ya normalizado."""
    alias, patron = boletines()
    out, vistos = [], set()
    for m in patron.finditer(texto_norm):
        bid = alias[m.group(1)]
        cola = texto_norm[m.end(): m.end() + 120]
        n = re.search(r"\b(?:numero|num|n o|no|n)\s*(\d{1,4})\b", cola)
        f = re.search(r"\b(\d{1,2} de [a-z]+ de \d{4})\b", cola)
        clave = (bid, n.group(1) if n else "")
        if clave in vistos:
            continue
        vistos.add(clave)
        out.append((bid, n.group(1) if n else "", f.group(1) if f else ""))
    return out


def a_num(s):
    s = s.lower()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):  # «2.704»: punto de miles
        s = s.replace(".", "")
    if s.isdigit():
        return int(s)
    xs = [NUM.get(x) for x in s.split() if x != "y"]
    if not xs or None in xs:
        return None
    if all((a >= 100 and b < 100) or (30 <= a < 100 and b < 10) for a, b in zip(xs, xs[1:])):
        return sum(xs)
    return xs[-1]  # dos números seguidos («el grupo uno, dos plazas…»): cuenta el último


def analizar(xml_bytes):
    root = ET.fromstring(xml_bytes)
    md = root.find("metadatos")
    g = lambda t: (md.findtext(t) or "").strip() if md is not None else ""
    texto_el = root.find("texto")
    parrafos = [" ".join(p.itertext()).strip() for p in (texto_el.iter() if texto_el is not None else []) if p.tag in ("p", "td")]
    texto = "\n".join(x for x in parrafos if x)
    r = analizar_texto(texto)
    r.update({"rango": g("rango"), "fecha_disposicion": g("fecha_disposicion"), "departamento_md": g("departamento")})
    return r


def analizar_texto(texto):
    tn = norm(texto.replace("\n", " "))
    t = texto.lower()
    sin_tildes = t.translate(_TILDES)  # misma longitud: los números se buscan sin tildes y la denominación se toma del original
    plazas, vistos = [], set()
    for m in re.finditer(r"(?<![\w.])(" + NUMERO + r")\s+(plazas?)\s+(?:de|del|vacantes? de)\s+([^.;:\n]{3,120})", sin_tildes):
        n = a_num(m.group(1))
        den = t[m.start(3):m.end(3)]
        if den.startswith(("trabajo", "la presente", "las especialidades", "titularidad", "nuevo ingreso en")):
            continue
        if n and n <= 3000 and (n, den[:40]) not in vistos:
            vistos.add((n, den[:40]))
            plazas.append({"n": n, "denominacion": re.split(r",\s*(?:mediante|por el sistema|perteneciente|encuadrad|grupo|subgrupo|escala|de la plantilla|vacantes?|en régimen|con carácter|por)", den)[0].strip()})
    sistema = [s for s, p in [("concurso-oposicion", r"concurso[\s-]+oposici[oó]n"), ("oposicion", r"(?<![\s-])\boposici[oó]n\b|sistema de oposici[oó]n|por oposici[oó]n"),
                               ("concurso", r"sistema de concurso\b|mediante concurso\b|por concurso\b|concurso de m[eé]ritos"), ("libre_designacion", r"libre designaci[oó]n")]
               if re.search(p, t)]
    turno = [s for s, p in [("libre", r"turno libre|acceso libre|turno de acceso libre"), ("promocion_interna", r"promoci[oó]n interna"),
                             ("discapacidad", r"discapacidad"), ("movilidad", r"movilidad")] if re.search(p, t)]
    personal = [s for s, p in [("funcionario", r"funcionari"), ("laboral", r"personal laboral|laboral fij"), ("estatutario", r"estatutari"),
                                ("docente_universitario", r"cuerpos docentes universitarios|profesor titular|catedr[aá]tic")] if re.search(p, t)]
    grupos = sorted(set(re.findall(r"\b(?:subgrupo|grupo)\s+(A1|A2|C1|C2|A|B|C|E|AP)\b", texto)))
    estab = bool(re.search(r"estabilizaci[oó]n de(l)? empleo temporal|ley 20/2021", t))
    plazo = re.search(r"plazo de presentaci[oó]n de solicitudes[^.]{0,80}?(\w+ d[ií]as (?:h[aá]biles|naturales))", t)
    return {
        "boletines": citas_boletin(tn), "plazas": plazas[:30], "n_plazas": sum(p["n"] for p in plazas) if plazas else None,
        "sistema": sistema, "turno": turno, "personal": personal, "grupos": grupos, "estabilizacion": estab,
        "plazo": plazo.group(1) if plazo else "", "long_texto": len(texto),
    }
