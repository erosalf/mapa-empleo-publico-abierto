"""Enlace tema → norma: qué leyes, decretos y reglamentos cita cada tema de cada temario, con el tramo
(títulos, capítulos, artículos) cuando el tema lo precisa.

Dos fuentes de cita:
  · por número: «Ley 39/2015», «Real Decreto Legislativo 5/2015», «Reglamento (UE) 2016/679», «Llei 19/2014»…
  · por nombre: diccionario editable referencia/normas_alias.csv («Estatuto Básico del Empleado Público» → rdleg 5/2015).

Entrada: data/temarios/temas.csv.gz (scripts/temarios). Salida en data/grafo/:
  tema_norma.csv.gz   temario, i (orden del tema en su temario), n (número que le da el temario), norma, via (numero|alias), tramo, fecha_cita («30 octubre»)
  normas.csv          norma, rango, numero, anio, ccaa, fecha_cita, nombre, temas, temarios, convocatorias
La clave lleva «@<código INE de la comunidad>» en normas autonómicas («decreto 123/2010@07»): los decretos
y órdenes sin territorio explícito toman la comunidad del temario.
  cobertura.json      cuántos temas quedan enlazados
Uso: python3 scripts/grafo/normas.py
"""
import csv, gzip, json, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
TEMAS = RAIZ / "data/temarios/temas.csv.gz"
ALIAS = RAIZ / "referencia/normas_alias.csv"
SALIDA = RAIZ / "data/grafo"

csv.field_size_limit(10**8)


def plano(s):
    """Minúsculas, sin acentos; la puntuación pasa a espacio salvo «/» (para 39/2015)."""
    s = "".join(c for c in unicodedata.normalize("NFKD", (s or "").lower()) if not unicodedata.combining(c))
    s = s.replace("l·l", "ll")
    s = re.sub(r"[^a-z0-9/ñ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Rango → abreviatura usada en la clave. Orden: lo más largo primero.
RANGOS = [
    (r"real decreto legislativo|reial decret legislatiu|real decreto lexislativo", "rdleg"),
    (r"real decreto ley|reial decret llei|real decreto lei", "rdl"),
    (r"real decreto|reial decret", "rd"),
    (r"decreto foral legislativo", "dleg foral"),
    (r"decreto legislativo|decret legislatiu|decreto lexislativo", "dleg"),
    (r"decreto ley|decret llei|decreto lei", "dl"),
    (r"ley organica|llei organica|lei organica|lege organikoa", "lo"),
    (r"ley foral|llei foral|lei foral", "ley foral"),
    (r"ley|llei|lei", "ley"),
    (r"decreto foral", "decreto foral"),
    (r"decreto|decret", "decreto"),
    (r"orden|ordre", "orden"),
    (r"reglamento ue|reglamento ce|reglament ue|reglamento europeo", "reglamento ue"),
    (r"directiva ue|directiva ce|directiva", "directiva ue"),
]
RANGO_RE = "|".join(f"(?:{p})" for p, _ in RANGOS)
# Comunidades autónomas (código INE) y cómo se nombran en una cita («Ley de Cantabria 5/2018», «Llei 19/2014 de Catalunya»)
CCAA = [
    ("01", r"andalucia"), ("02", r"aragon"), ("03", r"asturias|principado de asturias"),
    ("04", r"illes balears|islas baleares|baleares|balears"), ("05", r"canarias"), ("06", r"cantabria"),
    ("07", r"castilla y leon"), ("08", r"castilla la mancha"), ("09", r"cataluna|catalunya"),
    ("10", r"comunitat valenciana|comunidad valenciana|valenciana"), ("11", r"extremadura"),
    ("12", r"galicia"), ("13", r"comunidad de madrid|madrid"), ("14", r"region de murcia|murcia"),
    ("15", r"navarra|nafarroa"), ("16", r"pais vasco|euskadi|euskal"), ("17", r"la rioja|rioja"),
    ("18", r"ceuta"), ("19", r"melilla"),
]
CCAA_RE = [(c, re.compile(rf"\b(?:{p})\b")) for c, p in CCAA]
MESES = "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|gener|febrer|marc|maig|juny|juliol|agost|setembre|octubre|novembre|desembre|xaneiro|febreiro|xuno|xullo|outubro|decembro"
# «ley 39/2015», «ley de cantabria 5/2018», «decreto foral legislativo 251/1993, de 30 de agosto»
NUM = re.compile(rf"\b({RANGO_RE})(?:\s+(?:de|del|de la|de les|de las|d)\s+((?:[a-zñ]+\s+){{1,3}}?))?\s*(?:n\s*o?\s+|num\s+|numero\s+)?(\d{{1,4}})\s*/\s*(\d{{4}}|\d{{2}})\b"
                 rf"(?:\s+(?:de|del)\s+(\d{{1,2}})\s+(?:de\s+|d\s+)?({MESES}))?")
NUM_UE = re.compile(r"\b(reglamento(?: de ejecucion| delegado)? (?:ue|ce|cee|euratom)|directiva (?:ue|ce|cee)|reglamento|directiva)\s+(?:n\s*o?\s+|num\s+|numero\s+)?(\d{1,4})\s*/\s*(\d{1,4})\b")
# Órdenes ministeriales con sigla: «Orden TMA/851/2021», «HAP/1650/2015»
ORDEN_SIGLA = re.compile(r"\b(?:orden\s+)?([a-z]{3,4})\s*/\s*(\d{1,5})\s*/\s*(\d{4})\b")
# Rangos que casi siempre son autonómicos cuando no dicen otra cosa
AUTONOMICOS = {"decreto", "dleg", "dl", "orden", "ley foral", "decreto foral", "dleg foral"}
NUMERO = r"(?:n\s*o?\s+|num\s+|numero\s+)?"

ROMANO = r"[ivxl]+"
TRAMO = re.compile(
    rf"\b(?:(titulo|titol|capitulo|capitol|libro|llibre|seccion|seccio)s?\s+({ROMANO}|\d+|preliminar)"
    rf"(?:\s*(?:a|al|y|i|e)\s+({ROMANO}|\d+))?"
    rf"|(articulos?|arts?|article|articles|artigos?)\s+(\d+)(?:\s*(?:a|al|y|i|e)\s+(\d+))?"
    rf"|(disposicion(?:es)? adicional(?:es)?|disposicion(?:es)? transitoria(?:s)?))")


def rango_abrev(r):
    for p, a in RANGOS:
        if re.fullmatch(p, r):
            return a
    return r


def anio4(a):
    if len(a) == 4:
        return a
    n = int(a)
    return str(1900 + n if n > 30 else 2000 + n)


def cargar_alias():
    out = []
    with open(ALIAS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.append((r["norma"], re.compile(r"\b(?:" + r["patron"] + r")"), r["nombre"]))
    return out


def tramos_tras(t, ini, fin):
    """Tramos (título, capítulo, artículos) que aparecen entre ini y fin del texto plano."""
    out = []
    for m in TRAMO.finditer(t, ini, fin):
        if m.group(1):
            out.append(f"{m.group(1)[:3]} {m.group(2)}" + (f"-{m.group(3)}" if m.group(3) else ""))
        elif m.group(4):
            out.append(f"art {m.group(5)}" + (f"-{m.group(6)}" if m.group(6) else ""))
        elif m.group(7):
            out.append("disp " + ("adicional" if "adicional" in m.group(7) else "transitoria"))
    return out


def es_anio(x):
    return len(x) == 4 and 1950 <= int(x) <= 2026


def territorio(palabras, ventana):
    for c, rx in CCAA_RE:
        if (palabras and rx.search(palabras)) or rx.search(ventana):
            return c
    return ""


def citas(texto, alias, ccaa=""):
    """[(norma, via, tramo, fecha_cita)] en orden de aparición; sin repetir norma.
    ccaa = comunidad del temario: se usa para decretos y órdenes que no dicen de dónde son."""
    t = plano(texto)
    vistas, out = set(), []

    def poner(k, via, ini, fin, fecha=""):
        if k not in vistas:
            vistas.add(k); out.append((k, via, ini, fin, fecha))

    for m in NUM_UE.finditer(t):
        a, b = m.group(2), m.group(3)
        tipo = "directiva ue" if m.group(1).startswith("directiva") else "reglamento ue"
        if m.group(1) in ("reglamento", "directiva") and not re.search(r"\b(ue|ce|cee|union europea|parlamento europeo)\b", t[m.end():m.end() + 80]):
            continue  # «reglamento 5/2010» sin más: no sabemos que sea europeo
        anio, num = (a, b) if es_anio(a) and not es_anio(b) else (b, a) if es_anio(b) else (a, b)
        poner(f"{tipo} {anio}/{int(num)}", "numero", m.start(), m.end())
    for m in NUM.finditer(t):
        r = rango_abrev(m.group(1))
        if r in ("reglamento ue", "directiva ue"):
            continue
        anio = anio4(m.group(4))
        if not es_anio(anio) and r != "orden":
            continue
        ventana = t[m.end():m.end() + 70]
        terr = territorio(m.group(2) or "", ventana if r in ("ley", "lo", "decreto", "dleg", "dl", "ley foral") else "")
        if r == "ley" and not terr and ccaa:
            idioma = m.group(1)
            if (idioma == "llei" and ccaa in ("09", "10", "04")) or (idioma == "lei" and ccaa == "12"):
                terr = ccaa
        if r in ("ley foral", "decreto foral", "dleg foral") and not terr:
            terr = "15"
        if r == "lo":
            terr = ""  # las leyes orgánicas siempre son estatales
        if not terr and r in AUTONOMICOS and ccaa:
            terr = ccaa
        k = f"{r} {int(m.group(3))}/{anio}" + (f"@{terr}" if terr else "")
        fecha = f"{m.group(5)} {m.group(6)}" if m.group(5) else ""
        poner(k, "numero", m.start(), m.end(), fecha)
    for m in ORDEN_SIGLA.finditer(t):
        if m.group(1) in ("ley", "rd", "art", "pag", "num"):
            continue
        poner(f"orden {m.group(1).upper()}/{int(m.group(2))}/{m.group(3)}", "numero", m.start(), m.end())
    for k, rx, _ in alias:
        m = rx.search(t)
        if m:
            if k == "constitucion" and re.search(r"constitucion (francesa|italiana|alemana|europea|de cadiz|de 1812|de 1931)", t):
                continue
            poner(k, "alias", m.start(), m.end())
    out.sort(key=lambda x: x[2])
    res = []
    for i, (k, via, ini, fin, fecha) in enumerate(out):
        hasta = out[i + 1][2] if i + 1 < len(out) else len(t)
        tr = tramos_tras(t, fin, hasta) or tramos_tras(t, max(0, ini - 60), ini)
        res.append((k, via, "|".join(dict.fromkeys(tr))[:200], fecha))
    return res, t


def partes_clave(k):
    m = re.match(r"^(.*?) (\d+)/(\d+)$", k)
    if not m:
        return k, "", ""
    r, a, b = m.groups()
    if r in ("reglamento ue", "directiva ue"):
        return r, b, a
    return r, a, b


def main():
    alias = cargar_alias()
    nombres = {k: n for k, _, n in alias}
    SALIDA.mkdir(parents=True, exist_ok=True)
    ccaa_de = {}
    with open(RAIZ / "data/temarios/temarios.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ccaa_de[r["temario"]] = r.get("ccaa", "")
    fechas = defaultdict(Counter)
    n_temas = con = con_num = 0
    por_norma = defaultdict(lambda: [0, set(), set()])
    with gzip.open(TEMAS, "rt", encoding="utf-8") as f, \
            gzip.open(SALIDA / "tema_norma.csv.gz", "wt", encoding="utf-8", newline="") as g:
        w = csv.writer(g)
        w.writerow(["temario", "i", "n", "norma", "via", "tramo", "fecha_cita"])
        orden = Counter()
        for r in csv.DictReader(f):
            n_temas += 1
            orden[r["temario"]] += 1
            cs, _ = citas(r["texto"], alias, ccaa_de.get(r["temario"], ""))
            if cs:
                con += 1
                con_num += any(c[1] == "numero" for c in cs)
            for k, via, tr, fecha in cs:
                w.writerow([r["temario"], orden[r["temario"]], r["n"], k, via, tr, fecha])
                if fecha:
                    fechas[k][fecha] += 1
                d = por_norma[k]
                d[0] += 1
                d[1].add(r["temario"])
                d[2].add(r["temario"].split("#")[0])
    with open(SALIDA / "normas.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["norma", "rango", "numero", "anio", "ccaa", "fecha_cita", "nombre", "temas", "temarios", "convocatorias"])
        for k, (nt, tms, cvs) in sorted(por_norma.items(), key=lambda x: -len(x[1][2])):
            base, _, terr = k.partition("@")
            r, num, an = partes_clave(base)
            fc = fechas[k].most_common(1)[0][0] if fechas[k] else ""
            w.writerow([k, r, num, an, terr, fc, nombres.get(k, ""), nt, len(tms), len(cvs)])
    cob = {"temas": n_temas, "temas_con_norma": con, "parte": round(con / max(n_temas, 1), 3),
           "temas_con_numero": con_num, "normas_distintas": len(por_norma)}
    (SALIDA / "cobertura.json").write_text(json.dumps(cob, ensure_ascii=False, indent=1))
    print(json.dumps(cob, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
