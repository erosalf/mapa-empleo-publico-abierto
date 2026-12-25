"""Documentos de una convocatoria a partir del XML de la disposición del BOE (diario_boe/xml.php?id=...).

Saca, sin descargar nada más:
- anexos (número, título y tipo: temario, solicitud, bases, tribunal, plazas, méritos...);
- si las bases y el temario están en el propio texto del BOE o en otro boletín (y cuál);
- enlaces que cita el texto, clasificados (inscripción electrónica, web del proceso, sede, pago de tasa...);
- menciones al modelo 790, a la plantilla de respuestas y al lugar donde se publicarán los ejercicios;
- referencias anteriores y posteriores que el propio BOE asocia a la disposición (admitidos, tribunal, aprobados...).
"""
import re, sys, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import norm
from boe_texto import citas_boletin

VERSION = 2  # se vuelve a analizar todo lo que tenga una versión anterior

TIPOS_ANEXO = [
    ("temario", r"\b(programa|temario|materias|contenidos? (del|de las) (ejercicio|prueba)|relacion de temas)\b"),
    ("solicitud", r"\b(solicitud|instancia|modelo de|formulario|instrucciones para (cumplimentar|presentar|rellenar))\b"),
    ("bases", r"\bbases\b"),
    ("tribunal", r"\b(tribunal|organo de seleccion|comision (de seleccion|juzgadora|calificadora|de valoracion))\b"),
    ("meritos", r"\b(merito|baremo|valoracion|certificad)"),
    ("ejercicios", r"\b(ejercicio|pruebas? (fisica|medica|selectiva)|descripcion del proceso|cuadro medico|exclusiones medicas)"),
    ("plazas", r"\b(plazas|puestos|vacantes|especialidades|perfil)\b"),
]

IGNORAR = re.compile(r"boe\.es/boe/dias|aepd\.es|proteccion-de-datos|proteccion_datos|politica-de-privacidad|clausulas-informativas|"
                     r"certificados-electronicos|carpeta/clave|centrodeservicios\.redsara|/PAG/PID|tutela-de-los-derechos|readspeaker", re.I)
CONTEXTO_WEB = re.compile(r"(publicar|anunci|informaci|tabl[oó]n|p[aá]gina web|web|portal|consult|difundir|hara[nr]? p[uú]blic|"
                          r"se expondr|lista|relaci[oó]n)", re.I)


def clasificar_url(url, ctx):
    u, c = url.lower(), ctx.lower()
    if IGNORAR.search(u):
        return ""
    if "ips.redsara.es" in u or "/pag/ips" in u or "/empleopublico/ips" in u:
        return "inscripcion"
    if "rec.redsara.es" in u or "registro" in u and "sede" in u:
        return "registro"
    if "agenciatributaria" in u or "mipago" in u or "pago" in u and ("tasa" in c or "pago" in c):
        return "tasa"
    if re.search(r"solicitud|inscrip|instancia|formulario|tramit", c[-160:]) and re.search(r"sede|tramit|solicitud|inscrip|formulario", u + c[-80:]):
        return "inscripcion"
    if CONTEXTO_WEB.search(c[-200:]):
        return "web_proceso"
    if "sede" in u:
        return "sede"
    return "web"


def limpia_url(u):
    u = u.strip().rstrip(".,;:»)")
    if u.startswith("www."):
        u = "https://" + u
    return u


def parrafos(root):
    texto_el = root.find("texto")
    out = []
    if texto_el is None:
        return out
    for el in texto_el.iter():
        if el.tag in ("p", "td", "th"):
            t = " ".join(" ".join(el.itertext()).split())
            if t:
                out.append((el.get("class", "") if el.tag == "p" else el.tag, t))
    return out


def referencias(root, tipo):
    out = []
    for r in root.findall(f"analisis/referencias/{tipo}/*"):
        ref = r.get("referencia", "")
        if ref:
            out.append([ref, (r.findtext("palabra") or "").strip(), " ".join((r.findtext("texto") or "").split())[:240]])
    return out


def anexos(ps):
    """[(numero, titulo, tipo, indice_parrafo)]"""
    out = []
    for i, (cls, t) in enumerate(ps):
        if cls in ("anexo_num", "anexo") or (cls.startswith("centro") and re.match(r"^(ANEXO|ANEJO|AP[EÉ]NDICE)\b", t, re.I)):
            num = t[:40]
            tit = ""
            if len(t) > 12 and not re.match(r"^(ANEXO|ANEJO|AP[EÉ]NDICES?)\s*[IVXLC0-9\-\.]*\s*$", t, re.I):
                tit = re.sub(r"^(ANEXO|ANEJO|AP[EÉ]NDICES?)\s*[IVXLC0-9\-\.]*\s*[:.\-–]?\s*", "", t, flags=re.I)
            elif i + 1 < len(ps):
                tit = ps[i + 1][1]
            tn = norm(tit)
            if re.match(r"^(d|don|dona|d ª|el la)\b", tn) or "……" in tit or "....." in tit:
                tipo = "solicitud"  # modelo para rellenar (solicitud o declaración)
            else:
                tipo = next((k for k, p in TIPOS_ANEXO if re.search(p, tn)), "otro")
            mm = re.match(r"^((?:ANEXO|ANEJO|AP[EÉ]NDICES?)\s*[IVXLC0-9\-\.]*)", num, re.I)
            out.append([mm.group(1).strip() if mm else num, tit[:160], tipo, i])
    return out


def cuenta_temas(ps, desde, hasta):
    n = 0
    for cls, t in ps[desde:hasta]:
        if re.match(r"^(tema\s+)?\d{1,3}\s*[\.\-–:)]\s*\S", t, re.I) and len(t) > 15:
            n += 1
    return n


def analizar(xml_bytes):
    root = ET.fromstring(xml_bytes)
    ps = parrafos(root)
    texto = "\n".join(t for _, t in ps)
    tl = texto.lower()
    tn = norm(texto.replace("\n", " "))
    anx = anexos(ps)

    # Encabezados de bases en el cuerpo (antes del primer anexo)
    fin_cuerpo = anx[0][3] if anx else len(ps)
    cab_bases = any(re.match(r"^bases( de la convocatoria| generales| especificas|)\s*$", norm(t)) for c, t in ps[:fin_cuerpo]
                    if c.startswith("centro") or c in ("titulo", "articulo", "capitulo_tit", "titulo_tit"))
    bases_numeradas = len(re.findall(r"\n(?:base\s+)?(?:primera|segunda|tercera|cuarta|quinta|\d{1,2}\.?\s)", tl)) >= 5
    bases_aqui = cab_bases or any(a[2] == "bases" for a in anx) or (len(texto) > 15000 and bases_numeradas)

    # Temario: anexo de programa/temario, o encabezado "Programa"/"Temario" en el cuerpo
    tem = [a for a in anx if a[2] == "temario"]
    temas = 0
    for a in tem:
        sig = next((b[3] for b in anx if b[3] > a[3]), len(ps))
        temas += cuenta_temas(ps, a[3], sig)
    if not tem:
        # Anexo cuyo contenido es una lista de temas («Tema 1. ...»), aunque su título no lo diga (p. ej., «Grupo primero»)
        for k, a in enumerate(anx):
            sig = anx[k + 1][3] if k + 1 < len(anx) else len(ps)
            nt = sum(1 for _, t in ps[a[3]:sig] if re.match(r"^tema\s+\d{1,3}\b", t, re.I))
            if nt >= 5:
                a[2] = "temario"
                tem.append(a)
                temas += nt
    if not tem:
        nt = sum(1 for _, t in ps if re.match(r"^tema\s+\d{1,3}\b", t, re.I))
        if nt >= 8:
            tem = [["", "Relación de temas", "temario", 0]]
            temas = nt
    if not tem:
        for i, (c, t) in enumerate(ps):
            if c.startswith("centro") and re.match(r"^(programa|temario)\b", norm(t)):
                tem = [["", t[:160], "temario", i]]
                temas = cuenta_temas(ps, i, len(ps))
                break

    # Boletín donde están las bases (anuncios de entidades locales, universidades, CCAA...)
    bases_boletin = []
    for frase in re.split(r"(?<=\.)\s+", tn):
        if "bases" in frase and ("publicad" in frase or "publica" in frase or "insert" in frase):
            for b, n, f in citas_boletin(frase):
                if [b, n, f] not in bases_boletin:
                    bases_boletin.append([b, n, f])
    convocatoria_boletin = []
    if not bases_boletin:
        for frase in re.split(r"(?<=\.)\s+", tn):
            if "convocatoria" in frase and ("publicad" in frase or "publicara" in frase or "publica" in frase):
                for b, n, f in citas_boletin(frase):
                    if [b, n, f] not in convocatoria_boletin:
                        convocatoria_boletin.append([b, n, f])

    # Enlaces con su contexto
    enlaces, vistos = [], set()
    for m in re.finditer(r"(?:https?://|www\.)[^\s<>\"»«)]+", texto):
        u = limpia_url(m.group(0))
        clave = u.lower().rstrip("/")
        if clave in vistos or len(u) < 12:
            continue
        vistos.add(clave)
        ctx = texto[max(0, m.start() - 260): m.start()].replace("\n", " ")
        tipo = clasificar_url(u, ctx)
        if tipo in ("web_proceso", "web", "sede") and re.search(r"\bbases\b[^.]{0,160}$", ctx, re.I) and \
                re.search(r"(p[uú]blic|consulta|disponibles?|encontrar|insert)", ctx[-200:], re.I) and \
                not re.search(r"(conformidad con|previst[oa]s? en|establecid[oa]s? en|seg[uú]n|indicad[oa]s? en|forma prevista en) (las|dichas|estas|sus|las propias) bases", ctx, re.I):
            tipo = "bases_web"
        if tipo:
            enlaces.append([u[:300], tipo, " ".join(ctx.split())[-140:]])

    modelo_790 = bool(re.search(r"modelo (oficial )?790|modelo 790", tl))
    plantilla = bool(re.search(r"plantilla (correctora|de respuestas|provisional|definitiva)|plantillas de respuestas", tl))
    cuestionarios = bool(re.search(r"(se publicar[aá]n?|har[aá] p[uú]blic[oa]s?)[^.]{0,120}(cuestionario|enunciado|ejercicio)", tl))
    md = root.find("metadatos")
    return {
        "version": VERSION,
        "titulo": (md.findtext("titulo") if md is not None else "") or "",
        "long_texto": len(texto),
        "anexos": [a[:3] for a in anx][:40],
        "bases_aqui": bases_aqui,
        "bases_boletin": bases_boletin[:4],
        "convocatoria_boletin": convocatoria_boletin[:4],
        "temario_aqui": bool(tem),
        "temario_anexo": (tem[0][0] + " " + tem[0][1]).strip()[:160] if tem else "",
        "n_temas": temas,
        "solicitud_anexo": next((f"{a[0]} {a[1]}".strip()[:160] for a in anx if a[2] == "solicitud"), ""),
        "modelo_790": modelo_790,
        "plantilla": plantilla,
        "cuestionarios": cuestionarios,
        "enlaces": enlaces[:25],
        "anteriores": referencias(root, "anteriores")[:20],
        "posteriores": referencias(root, "posteriores")[:60],
    }


if __name__ == "__main__":
    import json
    for f in sys.argv[1:]:
        r = analizar(Path(f).read_bytes())
        print(f, json.dumps(r, ensure_ascii=False)[:1500], "\n")
