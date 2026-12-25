"""BOCM (Comunidad de Madrid, también boletín provincial): sumario XML diario, con la Administración local."""
import datetime as dt, re, xml.etree.ElementTree as ET
from pathlib import Path
from comun import http
from clasificar import es_empleo
from boletines.base import dias, guardar_json, leer_json, agotado, marcas

BOLETIN, CCAA, PROVINCIA = "bocm", "13", "28"
URL = "https://www.bocm.es/boletin/CM_Boletin_BOCM/{d:%Y/%m/%d}/BOCM-{d:%Y%m%d}{n}.xml"


def parsear(xml):
    r = ET.fromstring(xml)
    out = []
    for s in r.iter("seccion"):
        for a in s.iter("apartado"):
            ap = a.get("nombre") or ""
            for o in a.iter("organismo"):
                org = o.get("nombre") or ""
                for d in o.iter("disposicion"):
                    t = re.sub(r"\s+", " ", d.findtext("titulo") or "").strip()
                    personal = "personal" in ap.lower() and not re.match(r"(ceses?|nombramientos?|destinos?|situaciones?|relaci[oó]n de puestos)\b", t, re.I)
                    if not es_empleo(t, personal):
                        continue
                    dep = org
                    if "ADMINISTRACI" in (s.get("nombre") or "").upper() and "LOCAL" in (s.get("nombre") or "").upper() \
                            and not re.match(r"(MANCOMUNIDAD|CONSORCIO|ENTIDAD|ORGANISMO|PATRONATO|INSTITUTO|FUNDACI|EMPRESA|AGENCIA|SOCIEDAD|AYUNTAMIENTO)", org.upper()):
                        dep = "Ayuntamiento de " + org.title()
                    out.append({"id": d.findtext("identificador"), "seccion": s.get("nombre") or "", "epigrafe": ap,
                                "departamento": dep, "titulo": t, "url_html": d.findtext("url_html") or "", "url_pdf": d.findtext("url_pdf") or ""})
    return out


def recoger(cache, desde, fin):
    base = Path(cache) / BOLETIN
    vacios, guardar = marcas(base / "sin_boletin.txt")
    hoy, n, anio = dt.date.today(), 0, None
    try:
        for d in dias(desde):
            if d.year != anio:
                anio, n = d.year, 0
            if agotado(fin):
                break
            existentes = sorted((base / str(d.year)).glob(f"{d:%Y%m%d}-*.json.gz"))
            if existentes:
                n = max(n, int(existentes[-1].name.split("-")[1].split(".")[0]))
                if (hoy - d).days > 2:
                    continue
            if f"{d:%Y%m%d}" in vacios:
                continue
            hallado = False
            for k in (1, 2, 3):
                st, body = http(URL.format(d=d, n=n + k), timeout=60, pausa=0.3)
                if st == 200 and body.lstrip().startswith(b"<"):
                    n += k
                    hallado = True
                    guardar_json(base / str(d.year) / f"{d:%Y%m%d}-{n}.json.gz", {"fecha": f"{d:%Y-%m-%d}", "numero": n, "items": parsear(body)})
                    break
            if not hallado and (hoy - d).days > 2:
                vacios.add(f"{d:%Y%m%d}")
    finally:
        guardar()


def items(cache):
    for f in sorted((Path(cache) / BOLETIN).glob("*/*.json.gz")):
        b = leer_json(f)
        for it in b["items"]:
            it["fecha"] = b["fecha"]
            yield it
