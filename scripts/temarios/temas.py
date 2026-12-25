"""Temas de un temario: lista de temas del anexo «Programa»/«Temario» de una convocatoria del BOE, con su bloque,
las normas que cita y la materia común a la que pertenece (Constitución, procedimiento administrativo, TREBEP...).
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import norm
from documentos.texto import parrafos, anexos, ET

TEMA = re.compile(r"^(?:tema\s+)?(\d{1,3})\s*[\.\-–—:)]\s*(\S.{6,})", re.I)
ENCABEZADO = re.compile(r"^(bloque|parte|grupo|materias?|m[oó]dulo|secci[oó]n|programa|temario|apartado|[IVX]{1,5}[\.\s ])", re.I)

# Materias comunes: la primera regla que encaja (sobre el texto normalizado del tema)
MATERIAS = [
    ("constitucion", r"constitucion espanola|la constitucion de 1978|tribunal constitucional|la corona|cortes generales|defensor del pueblo|derechos (y deberes )?fundamentales|estado social y democratico|reforma constitucional"),
    ("union_europea", r"union europea|derecho comunitario|derecho de la union|instituciones (de la union|europeas)|tratado de funcionamiento"),
    ("organizacion_territorial", r"organizacion territorial|comunidades autonomas|estatuto de autonomia|administracion autonomica"),
    ("gobierno_y_age", r"ley 50 1997|del gobierno|^el gobierno\b|administracion general del estado|ministerios|delegaciones del gobierno|organizacion de la administracion"),
    ("procedimiento_administrativo", r"ley 39 2015|procedimiento administrativo comun|acto administrativo|actos administrativos|recursos administrativos|silencio administrativo|revision de oficio"),
    ("regimen_juridico_sector_publico", r"ley 40 2015|regimen juridico del sector publico|organos colegiados|responsabilidad patrimonial|potestad sancionadora"),
    ("fuentes_del_derecho", r"fuentes del derecho|el reglamento|jerarquia normativa|principio de legalidad"),
    ("jurisdiccion_contenciosa", r"ley 29 1998|contencioso administrativ"),
    ("empleo_publico", r"estatuto basico del empleado publico|real decreto legislativo 5 2015|ley 7 2007|funcion publica|personal al servicio|empleados publicos|situaciones administrativas|regimen disciplinario|incompatibilidades|convenio colectivo|personal laboral"),
    ("igualdad", r"igualdad efectiva|ley organica 3 2007|igualdad de genero|igualdad entre mujeres y hombres|violencia de genero|ley organica 1 2004|ley organica 10 2022"),
    ("discapacidad", r"discapacidad|dependencia|accesibilidad universal"),
    ("transparencia", r"transparencia|ley 19 2013|buen gobierno|acceso a la informacion publica"),
    ("proteccion_de_datos", r"proteccion de datos|ley organica 3 2018|reglamento \(?ue\)? 2016 679|reglamento general de proteccion"),
    ("contratacion", r"contratos del sector publico|ley 9 2017|contratacion publica|contratacion administrativa"),
    ("presupuestos_hacienda", r"presupuest|ley 47 2003|ley general presupuestaria|gasto publico|haciendas locales|real decreto legislativo 2 2004|contabilidad publica|tributari|ley 58 2003|estabilidad presupuestaria"),
    ("subvenciones", r"subvenciones|ley 38 2003"),
    ("patrimonio", r"patrimonio de las administraciones|ley 33 2003|bienes de dominio publico"),
    ("regimen_local", r"regimen local|ley 7 1985|municipio|provincia como entidad|entidades locales|ordenanzas|pleno|alcalde"),
    ("administracion_electronica", r"administracion electronica|sede electronica|firma electronica|registro electronico|esquema nacional de (seguridad|interoperabilidad)"),
    ("prevencion_riesgos", r"prevencion de riesgos laborales|ley 31 1995|salud laboral|seguridad y salud en el trabajo"),
    ("seguridad_social", r"seguridad social|prestaciones|cotizacion"),
    ("atencion_ciudadania", r"atencion (al|a la) (ciudadan|public)|informacion administrativa|quejas y sugerencias|calidad de los servicios"),
    ("ofimatica", r"ofimatica|procesador de textos|hoja de calculo|microsoft|word|excel|libreoffice|correo electronico|sistemas operativos|windows"),
    ("informatica", r"bases de datos|redes|programacion|ciberseguridad|software|arquitectura de sistemas|desarrollo de aplicaciones|cloud|algoritm"),
    ("universidad", r"ley organica 2 2023|sistema universitario|estatutos de la universidad|universidad de|universitari"),
    ("sanidad", r"sistema nacional de salud|ley 14 1986|ley general de sanidad|servicio de salud|asistencia sanitaria|cuidados|paciente"),
    ("educacion", r"ley organica 2 2006|ley organica de educacion|curriculo|educacion (infantil|primaria|secundaria)|alumnado"),
    ("seguridad_policia", r"fuerzas y cuerpos de seguridad|ley organica 2 1986|policia|seguridad ciudadana|codigo penal|derecho penal|trafico y seguridad vial"),
    ("medio_ambiente", r"medio ambiente|evaluacion ambiental|aguas|montes|residuos|biodiversidad|cambio climatico"),
    ("urbanismo", r"urbanis|ordenacion del territorio|suelo|licencias urbanisticas|edificacion"),
    ("derecho_civil_mercantil", r"codigo civil|derecho civil|derecho mercantil|sociedades de capital|obligaciones y contratos"),
    ("economia", r"economia|macroeconom|microeconom|politica (monetaria|fiscal)|mercado"),
    ("gestion_publica", r"gestion publica|direccion publica|planificacion|evaluacion de politicas|gestion por objetivos|calidad"),
]
MATERIAS_RE = [(k, re.compile(p)) for k, p in MATERIAS]
NORMA = re.compile(r"\b(ley organica|ley|real decreto legislativo|real decreto ley|real decreto|decreto legislativo|decreto ley|decreto|orden|reglamento \(?ue\)?|directiva \(?ue\)?)\s+(\d{1,4}\s\d{4})\b")


def materia(texto_norm):
    for k, r in MATERIAS_RE:
        if r.search(texto_norm):
            return k
    return ""


def normas(texto_norm):
    out = []
    for m in NORMA.finditer(texto_norm):
        k = f"{m.group(1).replace('(', '').replace(')', '').strip()} {m.group(2).replace(' ', '/')}"
        if k not in out:
            out.append(k)
    if re.search(r"constitucion espanola", texto_norm) and "constitucion" not in out:
        out.insert(0, "constitucion")
    return out


def temas_de(ps, desde, hasta):
    bloque, out = "", []
    for cls, t in ps[desde:hasta]:
        m = TEMA.match(t)
        if m and int(m.group(1)) <= 400 and len(m.group(2)) >= 22:
            out.append({"bloque": bloque, "n": int(m.group(1)), "texto": m.group(2).strip()[:900]})
        elif cls.startswith("centro") or cls in ("anexo_tit", "titulo", "capitulo_tit") or (len(t) < 120 and ENCABEZADO.match(t)):
            bloque = t[:140]
        elif out and cls.startswith("parrafo") and len(out[-1]["texto"]) < 900 and not re.match(r"^ANEXO", t):
            out[-1]["texto"] = (out[-1]["texto"] + " " + t)[:900]  # continuación del tema anterior
    return out


def extraer(xml_bytes):
    """Lista de temas [{bloque, n, texto}] de los anexos de temario de una disposición (vacía si no hay temario)."""
    root = ET.fromstring(xml_bytes)
    ps = parrafos(root)
    anx = anexos(ps)
    res = []
    for k, a in enumerate(anx):
        sig = anx[k + 1][3] if k + 1 < len(anx) else len(ps)
        ts = temas_de(ps, a[3] + 1, sig)
        es_temario = a[2] == "temario" or sum(1 for _, t in ps[a[3]:sig] if re.match(r"^tema\s+\d", t, re.I)) >= 5
        if es_temario and len(ts) >= 3:
            tit = f"{a[0]} {a[1]}".strip()
            for t in ts:
                t["anexo"] = tit[:140]
            res += ts
    if not res:
        idx = [i for i, (c, t) in enumerate(ps) if re.match(r"^tema\s+\d", t, re.I)]
        if len(idx) >= 8:
            res = temas_de(ps, max(0, idx[0] - 3), len(ps))
            for t in res:
                t["anexo"] = ""
    for t in res:
        tn = norm(t["texto"])
        t["materia"] = materia(tn)
        t["normas"] = normas(tn)
    return res


if __name__ == "__main__":
    for f in sys.argv[1:]:
        ts = extraer(Path(f).read_bytes())
        print(f, len(ts), "temas")
        for t in ts[:6] + ts[-3:]:
            print("  ", t["bloque"][:30], "|", t["n"], t["texto"][:70], "|", t["materia"], t["normas"][:3])
