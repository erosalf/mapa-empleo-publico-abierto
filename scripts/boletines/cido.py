"""CIDO (Diputació de Barcelona): convocatorias de personal de las administraciones públicas catalanas (API JSON:API).

Recoge procesos de la Generalitat, ayuntamientos, consejos comarcales, diputaciones, universidades y entes
dependientes, publicados en el DOGC, los BOP o sus webs. Un registro por proceso selectivo.
"""
import datetime as dt, json
from pathlib import Path
from comun import http
from boletines.base import guardar_json, leer_json, agotado

BOLETIN, CCAA = "cido", "09"
API = "https://api.diba.cat/dadesobertes/cido/v1/oposicions?page[limit]=1000&page[offset]={}&sort=identificador&filter[identificador][GE]={}&include=documents"


CAMPOS_API = ("identificador", "ambit", "institucioDesenvolupat", "borsaTreball", "tipusPersonal", "titol", "urlCido", "urlWeb", "numPlaces",
              "sistemaSeleccio", "grupTitulacio")
RECIENTES_DIAS = 120  # más de un mes, para no dejar huecos entre dos recorridos completos


def recoger(cache, desde, fin):
    """Siempre los procesos de los últimos meses; el recorrido completo (unas 180 páginas), solo a primeros de mes."""
    base = Path(cache) / BOLETIN
    hoy = dt.date.today()
    descargar(base, "reciente", hoy - dt.timedelta(days=RECIENTES_DIAS), fin)
    if hoy.day <= 7 or not any(base.glob("pagina-*.json.gz")):
        descargar(base, "pagina", desde, fin)


def descargar(base, nombre, desde, fin):
    pagina = 0
    while not agotado(fin):
        url = API.format(pagina * 1000, f"{desde:%Y%m%d}").replace("[", "%5B").replace("]", "%5D")
        st, body = http(url, accept="application/vnd.api+json", timeout=300, pausa=1)
        if st != 200:
            raise RuntimeError(f"CIDO: error {st} en la página {pagina}")
        j = json.loads(body)
        datos = j.get("data") or []
        docs = {d["id"]: d["attributes"] for d in j.get("included", []) if d.get("type", "").startswith("oposicions-documents") or "dataPublicacio" in d.get("attributes", {})}
        out = []
        for o in datos:
            a = o["attributes"]
            ids = [d["id"] for d in (o.get("relationships", {}).get("documents", {}).get("data") or [])]
            a = {k: a.get(k) for k in CAMPOS_API}  # el resto (observaciones, resúmenes) puede traer nombres de aspirantes
            a["_documents"] = [{k: docs[i].get(k) for k in ("dataPublicacio", "butlleti", "numButlleti")} for i in ids if i in docs]
            a["_id"] = o["id"]
            out.append(a)
        guardar_json(base / f"{nombre}-{pagina:04d}.json.gz", out)
        if len(datos) < 1000:
            for f in base.glob(f"{nombre}-*.json.gz"):  # páginas que sobran de una descarga anterior más larga
                if int(f.name.split("-")[1].split(".")[0]) > pagina:
                    f.unlink()
            break
        pagina += 1


def items(cache):
    from boletines.citas import a_boletin
    vistos = set()
    base = Path(cache) / BOLETIN
    # primero las recientes: si un proceso está en las dos, vale la versión más nueva
    for f in sorted(base.glob("reciente-*.json.gz")) + sorted(base.glob("pagina-*.json.gz")):
        for a in leer_json(f):
            if a["_id"] in vistos:
                continue
            vistos.add(a["_id"])
            ident = a.get("identificador") or ""
            fecha = f"{ident[:4]}-{ident[4:6]}-{ident[6:8]}" if ident[:8].isdigit() else ""
            fechas = sorted(d["dataPublicacio"][:10] for d in a["_documents"] if d.get("dataPublicacio"))
            cit = sorted({f'{a_boletin(d.get("butlleti") or "")}:{d.get("numButlleti") or ""}:{(d.get("dataPublicacio") or "")[:10]}'
                          for d in a["_documents"] if a_boletin(d.get("butlleti") or "")})
            yield {"id": f"CIDO-{a['_id']}", "fecha": fechas[0] if fechas else fecha, "seccion": a.get("ambit") or "",
                   "departamento": (a.get("institucioDesenvolupat") or "").replace(" - ", ", "),
                   "epigrafe": ("Borsa de treball · " if a.get("borsaTreball") else "") + (a.get("tipusPersonal") or ""),
                   "titulo": a.get("titol") or "", "url_html": a.get("urlCido") or "", "url_pdf": a.get("urlWeb") or "",
                   "n_plazas": a.get("numPlaces") or "", "sistema": a.get("sistemaSeleccio") or "",
                   "personal": a.get("tipusPersonal") or "", "grupos": a.get("grupTitulacio") or "",
                   "boletines_citados": "|".join(cit), "tipo_acto": "convocatoria"}
