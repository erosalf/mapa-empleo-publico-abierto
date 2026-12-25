"""Quita datos personales de lo que se guarda: este repositorio es público.

Los boletines publican nombres y DNI (enteros o a medias) de aspirantes y personas nombradas. Aquí solo hace falta saber
qué plaza se convoca, dónde y cuándo, así que nada de eso se escribe en `data/` ni en las cachés.
- DNI y NIE, completos (con letra válida) o parcialmente ocultos: en cualquier texto y en las URL.
- Correos electrónicos en títulos y textos (los de contacto de cada entidad, en `empleadores.csv`, sí se conservan).
- Nombres de personas: detrás de un tratamiento (D., Dña., don…) y, en firmas, tribunales, nombramientos y ceses, por el cargo o por
  el nombre de pila.
"""
import re

LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"
COMPLETO = re.compile(r"(?<![\w.%])(?:\d{8}|\d{1,2}\.\d{3}\.\d{3}|[XYZ][- ]?\d{7})[- ]?([A-Z])(?!\w)")
TRAS_DNI = re.compile(r"(?i)\b(d\.?\s?n\.?\s?i\.?|n\.?\s?i\.?\s?[ef]\.?)((?:\s*(?:n[úu]mero|n\.?\s?[ºo°]\.?|:|/))*\s*)[\dXYZxyz*][\d.*xX -]{4,}[A-Za-z]?\b\**")
OCULTO = re.compile(r"[\dXYZ]{0,4}\*{2,}[ -]?\d{2,5}[ -]?\*{0,4}[A-Z]?(?!\w)|(?<![\w*])[\dXYZ]{1,6}\*{3,}[A-Z]?(?!\w)")
MAY = r"[A-ZÁÉÍÓÚÀÈÒÏÜÑÇ]"
NO_NOMBRE = r"(?!D\.|D\.?ª|D[ñÑ][aA]|Do[nñ]|DO[NÑ]|Jef[ea]\b|JEF[EA]\b|(?i:funcionari|personal|director|alcald|president|conceja|secretari|titular|profesor|catedr|resoluci|expediente|dni|nif)\w*)"
PALABRA = NO_NOMBRE + MAY + r"[\w'’·-]*\.?ª?\.?"
NOMBRE = rf"{PALABRA}(?:\s+(?:(?:de|del|la|las|los|y|i|e|da|do|dos)\s+){{0,3}}{PALABRA}){{1,7}}"
TRATAMIENTO = re.compile(rf"(?<!\w)(D\.\s?ª|D\.ª|Dª\.?|D\.|D\.?[ñÑ][aA]\.?|Dn\.|[dD]on|[dD]oña|DON|DOÑA|En|Na|Sr\.|Sra\.)\s+(?!Benito\b|BENITO\b)({NOMBRE})")
MINUSCULAS = re.compile(r"\b(don|doña|d\.|d\.ª|dña\.)\s+[^\d,;|]{5,60}?(?=,?\s*(?:con|provist[oa]|titular)\b[^|]{0,20}\b(?:dni|d\.n\.i|nif|nie)\b)")
PILA = ("Adrián Agustín Aitor Alba Alberto Alejandra Alejandro Alfonso Alfredo Alicia Almudena Álvaro Amparo Ana Andrea Andrés Ángel Ángela Ángeles "
        "Antonia Antonio Arturo Beatriz Belén Begoña Blanca Borja Carla Carlos Carmen Carolina Catalina Celia Cristian Cristina Daniel Daniela David Diego "
        "Dolores Domingo Eduardo Elena Elisa Emilio Encarnación Enrique Ernesto Esteban Esther Eugenia Eva Fátima Felipe Félix Fernando Francisca Francisco "
        "Gabriel Gema Gemma Gerardo Gloria Gonzalo Gregorio Guillermo Héctor Ignacio Inés Inmaculada Irene Isabel Ismael Iván Jaime Javier Jesús Joaquín "
        "Jordi Jorge José Josefa Josefina Juan Juana Julia Julián Julio Laura Leticia Lorena Lorenzo Lourdes Lucas Lucía Luis Luisa Manuel Manuela Marc Marcos "
        "Margarita María Mariano Marina Mario Marta Martín Mercedes Miguel Milagros Míriam Mónica Montserrat Natalia Nerea Nicolás Noelia Nuria Núria Olga Óscar "
        "Pablo Patricia Paula Pedro Pilar Rafael Ramón Raquel Raúl Rebeca Ricardo Roberto Rocío Rodrigo Rosa Rosario Rubén Salvador Samuel Sandra Santiago Sara "
        "Sergio Silvia Sofía Sonia Soledad Susana Teresa Tomás Vanesa Vanessa Verónica Vicente Víctor Virginia Xavier Yolanda").split()
SIN = str.maketrans("ÁÉÍÓÚáéíóú", "AEIOUaeiou")
_pila = sorted({v for n in PILA for v in (n, n.upper(), n.translate(SIN), n.upper().translate(SIN))}, key=len, reverse=True)
SUELTO = re.compile(rf"(?<![\w“\"«'])(?:M\.?ª\.?\s+)?(?:{'|'.join(_pila)})(?:\s+(?:(?:de|del|la|las|los|y)\s+){{0,3}}{PALABRA}){{2,4}}")
# Firmas y tribunales: «Fdo.: Nombre», «Vocal 1: Nombre», «El Alcalde, Nombre»
FIRMA = re.compile(rf"(?i:\b(fdo\.?|firmado(?: electr[óo]nicamente)?(?: por)?|(?:president|secretari|vocal)[aeo]?s?(?: suplente| titular)?(?: \d+)?)\s*:\s*)(?!(?i:el|la|los|las|un|una)\b)({NOMBRE})")
CARGO = re.compile(rf"(?i:\b(?:alcald\w+|alcalde\w*|batlle\w*|conce[jy]al\w*|regidor\w*|teniente de alcalde|president[ae]?|secretari[oa]?|suplente|titular|rector\w*|director\w*|gerente|diputad\w+|interventor\w*)"
                   rf"(?:[^.:;,\d]{{0,60}})?[\s,.:—-]+(?:(?:fdo|firmado)\W+)?)(?<!\bde )(?<!\bdel )(?<!\bDr\. )(?<!\bDra\. )((?:M\.?ª\.?\s+)?(?:{'|'.join(_pila)})(?:\s+(?:(?:de|del|la|las|los|y|i)\s+){{0,3}}{PALABRA}){{1,4}})")
ACTO = re.compile(r"(?i)nombra|\bces[ea]|cesar|adjudica|posesi[oó]n|jubila|excedencia|contrata|funcionari[oa] (?:de carrera|interin)|aprobad|admitid|a favor de|seleccionad|promovid|interpuest|renuncia")
NO_PERSONA = re.compile(r"(?i)(hospital|fundaci[oó]n|instituto|ies|ceip|colegio|escuela|universidad|centro|residencia|biblioteca|museo|teatro|conservatorio|calle|"
                        r"plaza|avenida|parque|complejo|consorcio|patronato|programa|ayudas?|becas?|premio|proyecto|cátedra|casa|pabell[oó]n|auditorio|cl[ií]nic\w*|rey|reina|pr[ií]ncipe|princesa|infantas?|universitari\w+|municipal|santa?|san|infanter[ií]a|cuerpo)\W*(?:(?:de|del|la|el)\s+)*[“\"«]?$")


CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
CORREOS_TRAS_URL = re.compile(rf"(?:\s*[,;]\s*{CORREO.pattern})+")
ES_URL = re.compile(r"\s*(?:\w+://|www\.)")


def _completo(m):
    s = re.sub(r"[ .-]", "", m.group())
    n = s[:-1].replace("X", "0").replace("Y", "1").replace("Z", "2")
    return "[DNI]" if LETRAS[int(n) % 23] == s[-1] and m.string[max(0, m.start() - 1):m.start()] != "/" or ES_URL.match(m.string) else m.group()


# Lugares, universidades, programas y centros que llevan nombre de persona
CONOCIDOS = re.compile(r"(?i)^(santiago de|alba de tormes|carlos iii|juan carlos i\b|miguel hern[áa]ndez de|juan de la cierva|ram[óo]n (y|i) cajal|mar[íi]a zambrano|margarita salas|beatriz galindo|"
                       r"mar[íi]a de maeztu|juan ram[óo]n jim[ée]nez|gregorio mara|mar[íi]a pita|marina (alta|baixa|mercante)|mar[íi]a cristina|rosa de)")


def _suelto(m):
    return m.group() if CONOCIDOS.search(m.group()) or NO_PERSONA.search(m.string[max(0, m.start() - 40):m.start()]) else "[nombre]"


CENTRO = re.compile(r"(?i)\b(hospital|residencia|fundaci[oó]\w*|unidad|ugc|centro|instituto|ies|ceip|escuela|colegio|museo|teatro)\b")


def _tras_cargo(m):
    n = m.group(m.lastindex)
    antes = m.group()[:-len(n)]
    return m.group() if CONOCIDOS.search(n) or NO_PERSONA.search(antes[-40:]) or CENTRO.search(antes) else antes + "[nombre]"


def limpia(t, nombres=True):
    """Texto sin DNI/NIE ni nombres de personas."""
    if t.lstrip().startswith("file:"):  # ruta del ordenador de quien publicó el anuncio: no es un enlace
        return ""
    if ES_URL.match(t):  # «https://web,correo@web,…»: solo la dirección
        t = CORREOS_TRAS_URL.sub("", t)
    if "*" in t or any(c.isdigit() for c in t):
        t = COMPLETO.sub(_completo, t)
        if ES_URL.match(t):
            t = re.sub(r"\*{2,}\d{2,5}\**[A-Z]?", "[DNI]", t)
        else:
            t = TRAS_DNI.sub(r"\1\2[DNI]", t)
            t = OCULTO.sub("[DNI]", t)
    if nombres and not ES_URL.match(t):
        t = CORREO.sub("[correo]", t)
        t = MINUSCULAS.sub(r"\1 [nombre]", t)
        t = TRATAMIENTO.sub(r"\1 [nombre]", t)
        t = FIRMA.sub(_tras_cargo, t)
        t = CARGO.sub(_tras_cargo, t)
        if ACTO.search(t):
            t = SUELTO.sub(_suelto, t)
    return t


# Campos con nombres de entidades (hay ayuntamientos y fundaciones con nombre de persona) o identificadores propios
SIN_NOMBRES = {"entidad_nombre", "entidad", "nombre", "departamento", "departamento_md", "organismo", "suborganismo", "Emisor", "organo_texto", "institucioDesenvolupat",
               "epigrafe", "seccion", "web", "puesto_catalogo", "puesto_generico", "resumen", "funciones", "alias", "contacto", "url", "base", "bloque", "bloques", "materia", "normas"}
INTACTOS = {"id", "uid", "entidad_uid", "convocatoria", "temario", "temario_a", "temario_b", "miembros", "clave", "DOCN", "_id", "identificador", "nif", "cif", "NIF", "CIF"}


def limpia_obj(o, clave=""):
    """Lo mismo para todos los textos de un registro (diccionarios y listas)."""
    if isinstance(o, str):
        return o if clave in INTACTOS or len(o) < 7 else limpia(o, clave not in SIN_NOMBRES)
    if isinstance(o, dict):
        return {k: limpia_obj(v, k) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [limpia_obj(v, clave) for v in o]
    return o
