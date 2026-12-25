#!/usr/bin/env python3
"""Listado de las convocatorias de un año con sus bases, temario y solicitud (para descargar).

Una fila por convocatoria de empleo (tipo_acto convocatoria, sin provisión de puestos) de todas las fuentes, con el mejor
enlace de cada documento según data/documentos/documentos.csv.gz y el número de temas de data/temarios/temarios.csv.
Salidas: data/documentos/convocatorias-AAAA.csv y, si está openpyxl, .xlsx (con una hoja de resumen).
Uso: listado.py DATA AÑO
"""
import csv, glob, gzip, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from comun import leer_csv, escribir_csv
from web_datos import puesto

DATA, ANIO = Path(sys.argv[1]), sys.argv[2]
ORDEN_CONF = ["texto_boe", "texto_boletin", "anuncio_enlazado", "enlace_oficial", "boletin_citado", "probable", "extracto_boe",
              "extracto_boletin", "pendiente_analizar", "mismo_cuerpo"]
ESTADO = {"texto_boe": "En el texto de la convocatoria", "texto_boletin": "En el texto del anuncio", "anuncio_enlazado": "En el anuncio del boletín citado",
          "enlace_oficial": "Documento enlazado por el convocante", "boletin_citado": "En otro boletín (portada, sin anuncio concreto)",
          "probable": "Probablemente en las bases (sin verificar)", "extracto_boe": "Solo extracto en el BOE", "extracto_boletin": "Solo anuncio (sin bases completas)",
          "pendiente_analizar": "Pendiente de leer"}


ILEGAL_XLSX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")  # caracteres de control que Excel no admite (PDF mal codificados)


def mejor(ds):
    ds = sorted(ds, key=lambda d: ORDEN_CONF.index(d["confianza"]) if d["confianza"] in ORDEN_CONF else 99)
    return ds[0] if ds else None


def main():
    docs = defaultdict(lambda: defaultdict(list))
    with gzip.open(DATA / "documentos" / "documentos.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            docs[r["convocatoria"]][r["tipo"]].append(r)
    temas = Counter()
    if (DATA / "temarios" / "temarios.csv").exists():
        for t in leer_csv(DATA / "temarios" / "temarios.csv"):
            temas[t["convocatoria"]] += int(t["n_temas"] or 0)
    fichas = {r["uid"]: r for r in leer_csv(DATA / "fichas.csv")} if (DATA / "fichas.csv").exists() else {}
    boletines = {b["id"]: b for b in leer_csv(DATA / "boletines.csv")} if (DATA / "boletines.csv").exists() else {}
    filas, res = [], defaultdict(Counter)
    for f in sorted(glob.glob(str(DATA / "publicaciones" / f"*-{ANIO}.csv"))):
        for p in leer_csv(f):
            if p["tipo_acto"] != "convocatoria" or p["proceso"] == "provision_puestos":
                continue
            d = docs.get(p["id"], {})
            b, t, s = mejor(d.get("bases", [])), mejor(d.get("temario", [])), mejor(d.get("solicitud", []))
            w = mejor(d.get("web", []))
            ent = fichas.get(p["entidad_uid"], {})
            bol = boletines.get(p["boletin"], {})
            completas = b is not None and b["confianza"] not in ("extracto_boe", "extracto_boletin", "pendiente_analizar")
            con_temario = t is not None and t["confianza"] != "probable"
            filas.append({
                "fecha": p["fecha"], "boletin": bol.get("siglas") or p["boletin"].upper(), "entidad": p["entidad_nombre"],
                "ambito": ent.get("ambito", ""), "ccaa": ent.get("ccaa", ""), "provincia": ent.get("provincia", ""),
                "puesto": puesto(p["plazas"], p["titulo"]) or p["epigrafe"], "plazas": p["n_plazas"], "sistema": p["sistema"],
                "personal": p["personal"], "grupos": p["grupos"], "titulo": p["titulo"][:400],
                "anuncio": p["url_html"] or p["url_pdf"],
                "bases": ESTADO.get(b["confianza"], b["confianza"]) if b else ("Pendiente de leer" if not d else "No identificadas"),
                "url_bases": b["url"] if b else "",
                "temario": (f"Sí ({temas[p['id']]} temas)" if temas[p["id"]] else "Sí") if con_temario else
                           (ESTADO["probable"] if t else ("Pendiente de leer" if not d else "No identificado")),
                "url_temario": t["url"] if t else "",
                "solicitud": s["titulo"] if s else "", "url_solicitud": s["url"] if s else "",
                "web_proceso": w["url"] if w else "", "id": p["id"],
            })
            k = "BOE" if p["boletin"] == "boe" else "Otros boletines"
            for clave in (k, "Total"):
                r = res[clave]
                r["convocatorias"] += 1
                r["leidas"] += 1 if d and not d.get("bases", [{}])[0].get("confianza") == "pendiente_analizar" else 0
                r["bases completas"] += 1 if completas else 0
                r["temario"] += 1 if con_temario else 0
                r["temario probable"] += 1 if t and not con_temario else 0
                r["solicitud"] += 1 if s else 0
    filas.sort(key=lambda r: (r["fecha"], r["id"]), reverse=True)
    campos = list(filas[0].keys()) if filas else ["id"]
    out = DATA / "documentos" / f"convocatorias-{ANIO}.csv"
    escribir_csv(out, filas, campos)
    print(f"{out}: {len(filas)} convocatorias", file=sys.stderr)
    for k, r in res.items():
        print(f"  {k}: " + ", ".join(f"{a} {b}" for a, b in r.items()), file=sys.stderr)
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError:
        return
    wb = Workbook()
    ws = wb.active
    ws.title = f"Convocatorias {ANIO}"
    ws.append(campos)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in filas:
        ws.append([int(r[c]) if c == "plazas" and str(r[c]).isdigit() else ILEGAL_XLSX.sub("", str(r[c])) for c in campos])
    for c in ("anuncio", "url_bases", "url_temario", "url_solicitud", "web_proceso"):
        col = campos.index(c) + 1
        for fila in ws.iter_rows(min_row=2, min_col=col, max_col=col):
            if fila[0].value:
                fila[0].hyperlink = fila[0].value
                fila[0].style = "Hyperlink"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for col, ancho in zip("ABCDEFGHIJKLMNOPQRSTUV", [11, 10, 40, 12, 18, 14, 40, 7, 16, 12, 8, 60, 30, 30, 30, 26, 30, 30, 30, 30, 18]):
        ws.column_dimensions[col].width = ancho
    rs = wb.create_sheet("Resumen")
    cols = ["convocatorias", "leidas", "bases completas", "temario", "temario probable", "solicitud"]
    rs.append(["Fuente"] + cols)
    for k in ("BOE", "Otros boletines", "Total"):
        if k in res:
            rs.append([k] + [res[k][c] for c in cols])
    rs.append([])
    rs.append(["Bases completas: el texto íntegro de las bases está en el anuncio o en el documento que enlaza. Temario: lista de temas "
               "encontrada en el texto. «Probablemente en las bases»: el anuncio cita el boletín donde están las bases, que suelen incluir el temario."])
    wb.save(out.with_suffix(".xlsx"))
    print(f"{out.with_suffix('.xlsx')}", file=sys.stderr)


if __name__ == "__main__":
    main()
