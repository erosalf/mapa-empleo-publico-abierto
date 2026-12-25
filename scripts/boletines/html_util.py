"""Ayudas para leer sumarios HTML: texto limpio y recorrido de cabeceras y disposiciones en orden."""
import html, re


def limpio(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def recorrer(txt, patrones):
    """Recorre txt en orden de aparición. patrones: {nombre: regex con grupos}. Devuelve [(nombre, match)]."""
    eventos = []
    for nombre, p in patrones.items():
        for m in re.finditer(p, txt, re.S | re.I):
            eventos.append((m.start(), nombre, m))
    eventos.sort(key=lambda e: e[0])
    return [(n, m) for _, n, m in eventos]


ENTE = re.compile(r"^(ayuntamiento|concello|ajuntament|udala|diputaci|deputaci|mancomunidad|mancomunitat|consorcio|consorci|"
                  r"patronato|organismo|instituto|fundaci|sociedad|empresa|entidad|junta|comunidad|agrupaci|consejo|consell|cabildo|"
                  r"gerencia|servicio|universidad|confederaci|subdelegaci|delegaci|direcci|consejer|conseller|ministerio|tribunal|"
                  r"juzgado|registro|parlamento|c[aá]mara|autoridad|agencia|xunta|gobierno|generalitat|comarca|"
                  r"[aá]rea|oficina|centro|hospital|escuela|colegio|asociaci|cofrad|parroquia|concejo|entidade|aguas|empresa)", re.I)


def nombre_local(s):
    """«Culleredo» o «AZUAGA» -> «Ayuntamiento de Culleredo»; deja como están los nombres que ya dicen qué ente son."""
    s = limpio(s)
    if not s or ENTE.match(s):
        return s.title() if s.isupper() else s
    return f"Ayuntamiento de {s.title() if s.isupper() else s}"
