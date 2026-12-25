"""Clasificación de publicaciones de empleo público por su título (común a todos los boletines)."""
import re

CAMPOS = ["id", "fecha", "boletin", "seccion", "departamento", "epigrafe", "titulo", "tipo_acto", "proceso",
          "entidad_uid", "entidad_nombre", "emparejado", "organo_texto",
          "n_plazas", "plazas", "sistema", "turno", "personal", "grupos", "estabilizacion", "plazo",
          "boletines_citados", "url_html", "url_pdf"]

ACTOS = [  # (tipo, patrón sobre el título en minúsculas); gana el primero que encaja
    ("correccion", r"correcci[oó]n de errores|se corrige|se corrigen"),
    ("oferta_empleo", r"oferta de empleo p[uú]blico"),
    ("admitidos", r"admitid|excluid"),
    ("tribunal", r"tribunal|comisi[oó]n de selecci[oó]n|[oó]rgano de selecci[oó]n|comisiones? (?:de valoraci|juzgadora)"),
    ("resultado", r"aprobad|superad|seleccionad|calificaci|puntuaci|propuesta de nombramiento|relaci[oó]n definitiva"),
    ("nombramiento", r"\bnombra|adjudica|se resuelve|resuelve el|resuelve la|se declara desiert|desiert"),
    ("convocatoria", r"convoca|convocatoria|bases|proceso selectivo|pruebas selectivas"),
]
PROCESO = [
    ("provision_puestos", r"provisi[oó]n de puestos?|libre designaci[oó]n|concurso (?:general|espec[ií]fico|de traslados|unitario)|puestos? de trabajo|comisi[oó]n de servicios"),
    ("docente_universitario", r"cuerpos docentes universitarios|profesor|catedr[aá]tic|plazas? de (?:personal )?docente"),
    ("ingreso", r"ingreso|acceso|plazas?|oposici[oó]n|estabilizaci[oó]n|bolsa|escala|cuerpo|categor[ií]a|personal laboral|proceso selectivo|pruebas selectivas"),
]


def clasifica(reglas, texto):
    t = (texto or "").lower()
    return next((k for k, p in reglas if re.search(p, t)), "otro")


# ¿Es una publicación de empleo público? (para boletines sin sección específica de oposiciones)
EMPLEO = re.compile(r"procesos? selectivos?|pruebas selectivas|oposici[oó]n|concurso[- ]oposici[oó]n|bolsas? de (?:empleo|trabajo)|"
                    r"plazas? de|personal (?:funcionario|laboral|estatutario|interino|docente)|funcionari[oa]s? (?:de carrera|interin)|"
                    r"provisi[oó]n de (?:puestos?|plazas?)|libre designaci[oó]n|tribunal calificador|[oó]rgano de selecci[oó]n|"
                    r"admitid[oa]s y excluid|aspirantes|oferta de empleo p[uú]blico|estabilizaci[oó]n de empleo|cuerpo de |escala de |"
                    # gallego, catalán y euskera
                    r"oferta de emprego|emprego p[uú]blico|prazas? de|persoal (?:funcionario|laboral)|admitid[oa]s e exclu[ií]d|"
                    r"proc[eé]s(?:sos)? selectius?|oferta d.ocupaci[oó]|ocupaci[oó] p[uú]blica|borsa de treball|places? de |"
                    r"personal funcionari|admesos i exclosos|aspirants|lan[- ]eskaintza|hautaprozes", re.I)
NO_EMPLEO = re.compile(r"subvenci|ayudas? (?:a|para|econ)|premios?\b|becas?\b|licitaci|contrataci[oó]n de (?:obras|servicios|suministro)|"
                       r"plazas? de aparcamiento|places? d.aparcament|plazas? escolares|plazas? residencial|alumnado|matr[ií]cula|admisi[oó]n de alumn|"
                       r"\bconvenio|notificaci[oó]n|emplazamiento|sancionador|recurso contencioso|^decreto|consejo escolar|"
                       r"vocales|tasas?\b|precios? p[uú]blicos?|relaci[oó]n(?:es)? de puestos de trabajo|^autos|ejecuci[oó]n de sentencia|^decreto", re.I)


def es_empleo(titulo, seccion_personal=False):
    t = titulo or ""
    if seccion_personal:
        return True
    return bool(EMPLEO.search(t)) and not NO_EMPLEO.search(t)
