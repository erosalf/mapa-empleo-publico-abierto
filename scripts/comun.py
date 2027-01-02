"""Utilidades comunes: normalización de nombres, carga del inventario y cliente HTTP educado."""
import csv, re, socket, sys, time, unicodedata, urllib.request, urllib.error, urllib.parse
from pathlib import Path
from privacidad import limpia_obj

RAIZ = Path(__file__).resolve().parent.parent
UA = "mapa-empleo-publico/0.2 (catalogo de empleo publico; datos abiertos)"

ARTICULOS = {"a", "o", "os", "as", "el", "la", "los", "las", "l'", "es", "sa", "ses", "els", "les", "lo"}
SINONIMOS = [
    (r"\b(ajuntament|concello|udala|ayto)\b", "ayuntamiento"),
    (r"\b(universitat|universidade|unibertsitatea)\b", "universidad"),
    (r"\b(diputacio|deputacion)\b", "diputacion"),
    (r"\b(consejo insular|consell insular)\b", "consell insular"),
    (r"\b(consejo comarcal|consell comarcal)\b", "consell comarcal"),
    (r"\b(consorci)\b", "consorcio"), (r"\b(mancomunitat)\b", "mancomunidad"),
    (r"\bo\s?a\b$", ""),
]


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm(s):
    """Nombre normalizado para comparar: minúsculas, sin acentos, sin puntuación ni paréntesis."""
    s = sin_acentos((s or "").lower())
    s = re.sub(r"\([^)]*\)", " ", s)
    s = s.replace("l·l", "ll").replace("’", "'")
    s = re.sub(r"[^a-z0-9'ñ ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for pat, rep in SINONIMOS:
        s = re.sub(pat, rep, s).strip()
    return re.sub(r"\s+", " ", s)


def variantes_lugar(nombre):
    """'Coruña, A' -> {'coruna a','a coruna','coruna'}; 'Alacant/Alicante' -> ambos."""
    out = set()
    for parte in re.split(r"\s*/\s*", nombre or ""):
        out.add(norm(parte))
        m = re.match(r"^(.*),\s*(\S+)$", parte)
        if m and norm(m.group(2)) in {norm(a) for a in ARTICULOS}:
            art = m.group(2)
            out.add(norm(f"{art}{'' if art.endswith(chr(39)) else ' '}{m.group(1)}"))
            out.add(norm(m.group(1)))
    out.discard("")
    return out


def leer_csv(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def escribir_csv(ruta, filas, campos):
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r in filas:
            w.writerow(limpia_obj(r))


_responde = {}


def responde(url):
    """¿Acepta conexiones el servidor? Se prueba una vez por servidor: los que no contestan gastarían minutos en cada intento."""
    u = urllib.parse.urlsplit(url)
    if u.scheme in urllib.request.getproxies():  # detrás de un proxy no hay conexión directa que probar
        return True
    clave = (u.hostname, u.port or (443 if u.scheme == "https" else 80))
    if clave not in _responde:
        _responde[clave] = False
        for _ in range(2):
            try:
                socket.create_connection(clave, timeout=15).close()
                _responde[clave] = True
                break
            except OSError as e:
                error = e
        else:
            print(f"{clave[0]}: no responde ({error})", file=sys.stderr, flush=True)
    return _responde[clave]


def http(url, accept=None, timeout=60, intentos=4, pausa=0.0, datos=None, cabeceras=None):
    """GET/POST con reintentos. Devuelve (status, bytes). 404 no se reintenta. Status 0: el servidor no responde."""
    if not responde(url):
        return 0, b""
    h = {"User-Agent": UA}
    if accept:
        h["Accept"] = accept
    h.update(cabeceras or {})
    ultimo = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers=h, data=datos)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            if pausa:
                time.sleep(pausa)
            return r.status, body
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return e.code, b""
            ultimo = e.code
            time.sleep(min(60, 3 * 2 ** i) if e.code in (429, 500, 502, 503, 504, 400) else 2)
        except Exception as e:  # red
            ultimo = repr(e)[:120]
            time.sleep(3 * 2 ** i)
    return ultimo if isinstance(ultimo, int) else 0, b""
