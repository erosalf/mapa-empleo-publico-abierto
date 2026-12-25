#!/usr/bin/env python3
"""Construye el inventario de empleadores públicos a partir de DIR3.

Uso: python3 -I scripts/build_inventory.py RAW_DIR OUT_DIR

Salidas en OUT_DIR:
  empleadores.csv   una fila por entidad con personalidad jurídica propia (empleador potencial)
  relaciones.csv    aristas del grafo: depende_de (orgánica) y ubicado_en (territorial)
  territorio.csv    nodos territoriales: CCAA, provincias y municipios (códigos INE)
  empleadores.json  los empleadores anidados por dependencia, agrupados por ámbito
  conteos.csv       recuento por ámbito y tipo
  unidades.csv.gz   todas las unidades orgánicas DIR3 (capa completa, comprimida)
"""
import csv, gzip, json, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

FILES = [("dir3_unidades_age.xlsx", "estatal"), ("dir3_unidades_ccaa.xlsx", "autonomico"),
         ("dir3_unidades_eell.xlsx", "local"), ("dir3_unidades_univ.xlsx", "universidades"),
         ("dir3_unidades_inst.xlsx", "otras_instituciones")]
# Las tres o cuatro columnas llamadas C_DNM_UD_ORGANICA se distinguen por la columna de código que las precede
DNM_AFTER = {"C_ID_UD_ORGANICA": "nombre", "C_ID_DEP_UD_SUPERIOR": "sup_nombre",
             "C_ID_DEP_UD_PRINCIPAL": "raiz_nombre", "C_ID_DEP_EDP_PRINCIPAL": "edp_nombre"}
FIELDS = {"C_ID_UD_ORGANICA": "id", "C_ID_NIVEL_ADMON": "nivel_admon", "C_ID_TIPO_ENT_PUBLICA": "tipo_ent",
          "N_NIVEL_JERARQUICO": "nivel", "C_ID_DEP_UD_SUPERIOR": "sup", "C_ID_DEP_UD_PRINCIPAL": "raiz",
          "B_SW_DEP_EDP_PRINCIPAL": "edp_flag", "C_ID_DEP_EDP_PRINCIPAL": "edp", "C_ID_ESTADO": "estado",
          "D_VIG_ALTA_OFICIAL": "alta", "NIF_CIF": "nif", "C_ID_AMB_PROVINCIA": "prov", "CONTACTOS": "contacto"}
REQUIRED = {"id", "nombre", "tipo_ent", "nivel", "sup", "nif"}


def s(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def norm(x):
    x = unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", x).strip()


def sheet_rows(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        ws.reset_dimensions()  # la dimensión declarada en estos XLSX es falsa (A1)
        yield ws.title, ws.iter_rows(values_only=True)


def read_units(path):
    for title, rows in sheet_rows(path):
        idx = None
        for row in rows:
            vals = [s(v) for v in row]
            if idx is None:
                if "C_ID_UD_ORGANICA" in vals:
                    i = vals.index("C_ID_UD_ORGANICA")
                    if vals[i + 1:i + 2] != ["C_DNM_UD_ORGANICA"]:
                        break  # hoja de leyenda
                    idx = {}
                    for j, h in enumerate(vals):
                        if h.endswith("C_DNM_UD_ORGANICA"):
                            idx[DNM_AFTER.get(vals[j - 1], f"dnm_{j}")] = j
                        elif h in FIELDS:
                            idx[FIELDS[h]] = j
                    if not REQUIRED <= idx.keys():
                        raise SystemExit(f"{path.name}: faltan columnas {REQUIRED - idx.keys()} (¿cambió el formato?)")
                continue
            d = {k: (vals[j] if j < len(vals) else "") for k, j in idx.items()}
            if d["id"]:
                yield d
        if idx is not None:
            return
    raise SystemExit(f"{path.name}: no encuentro la hoja de unidades")


def read_table(path, first_col_min=2):
    """Filas de un catálogo pequeño (lista de valores no vacíos), saltando cabeceras."""
    out = []
    if not path.exists():
        return out
    for _, rows in sheet_rows(path):
        for row in rows:
            vals = [s(v) for v in row if s(v)]
            if len(vals) >= first_col_min and not vals[0].startswith(("A(", "N(", "C", "Cód")):
                out.append(vals)
        break
    return out


# --------------------------------------------------------------------------- tipología
TIPO_ENT = {  # catálogo DIR3 de tipos de entidad pública -> tipo normalizado
    "MN": "ministerio", "OA": "organismo_autonomo", "OC": "organismo_autonomo", "OV": "organismo_autonomo",
    "AE": "agencia_estatal", "AT": "agencia_estatal", "EE": "entidad_publica_empresarial",
    "EP": "entidad_derecho_publico", "AI": "autoridad_independiente", "AP": "autoridad_portuaria",
    "EG": "entidad_gestora_seguridad_social", "MU": "mutua_colaboradora_ss", "SM": "sociedad_mercantil",
    "FN": "fundacion", "FU": "fundacion", "CS": "consorcio", "UN": "universidad", "CA": "comunidad_autonoma",
    "AY": "ayuntamiento", "DP": "diputacion", "CI": "cabildo_consell_insular", "CO": "comarca",
    "MC": "mancomunidad", "EM": "entidad_local_menor", "AM": "area_metropolitana", "AG": "agrupacion_local",
    "BE": "banco_de_espana", "CN": "organismo_publico", "FR": "organismo_publico", "OD": "organismo_publico",
    "CM": "camara", "CP": "colegio_profesional", "FS": "fondo_sin_personalidad",
}
NOMBRE_REGLAS = [  # tienen prioridad: el nombre suele ser más fiable que el tipo heredado
    ("fundacion", r"^(fundacion|fundacio|fundazioa|fundacion publica)\b|\bfundacion\b"),
    ("consorcio", r"^(consorcio|consorci|consorciu|partzuergo)\b"),
    ("sociedad_mercantil", r"(\bs\.?\s?a\.?\s?[um]?\.?$|\bs\.?\s?l\.?\s?u?\.?$|\bs\.?m\.?e\.?\b|sociedad (anonima|limitada|mercantil)|\bsau$|\bslu$|^empresa (municipal|publica|mixta|mpal)|\bs\.?a\.?m\.?$|\(s\.?a\.?\)|, s\.?a\.?\b)"),
    ("universidad", r"^(universidad|universitat|universidade|unibertsitatea)\b(?! popular)"),
    ("comarca", r"^(consell comarcal|comarca)\b"),
    ("cabildo_consell_insular", r"^(cabildo|excmo\.? cabildo|consell insular)\b"),
    ("mancomunidad", r"^(mancomunidad|mancomunitat|mankomunitatea)\b"),
    ("comunidad_regantes", r"^comunidad (general )?(de )?regantes|^cc\.? ?rr\.?|sindicato (general )?de riegos|^comunidad (general )?de usuarios|^junta central de usuarios"),
    ("organismo_autonomo", r"(organismo autonomo|^o\.?a\.?l?\.? |^patronato|^institut(o)? municipal)"),
    ("autoridad_portuaria", r"^autoridad portuaria"),
    ("ciudad_autonoma", r"^ciudad autonoma"),
    ("agencia", r"^(agencia|agencia publica|agencia estatal|agència|agentzia)\b"),
    ("servicio_de_salud", r"^(servicio (andaluz|canario|cantabro|gallego|madrileno|murciano|navarro|riojano|extremeno|aragones|vasco) de (la )?salud|servicio de salud|servei catala de la salut|institut catala de la salut|osakidetza|ib-?salut|servicio de salud de)"),
    ("servicio_publico_empleo", r"(servicio (publico )?(andaluz |canario |regional |navarro |riojano |vasco |gallego |extremeno |aragones |murciano |valenciano )?de empleo|servei public d.ocupacio|lanbide|servicio publico de empleo|^labora\b)"),
]
INSTITUCION_RE = re.compile(r"^(cortes|congreso|senado|consejo general del poder judicial|tribunal (constitucional|de cuentas|vasco)|defensor|consejo de estado|parlamento|asamblea|sindicatura|consello de contas|camara de (cuentas|comptos)|ararteko|sindic|junta general|juntas generales|consejo consultivo|consell (de garanties|consultiu|juridic|valencia de cultura|de l.audiovisual)|casa s\.?m\.?|valedor|procurador del comun|diputado del comun|audiencia de cuentas|consejo economico y social|consejo de cuentas|comision juridica|consejo juridico)")
ENTIDAD_KW_RE = re.compile(r"^(agencia|agència|instituto|institut|corporacion|sociedad|servicio (publico|\w+ de salud|\w+ de empleo)|consejo|banco|fondo|ente |entidad|organismo|consorcio|fundacion|empresa|gerencia|patronato|orquesta|radio|television|puertos|ferrocarril|centro de investigacion)")
NOMBRE_RE = [(t, re.compile(p)) for t, p in NOMBRE_REGLAS]
NO_EMPLEADOR_RE = re.compile(  # órganos/centros con NIF propio que no son entidades empleadoras
    r"^(c\.?\s?e\.?\s?i\.?\s?p|c\.?\s?p\.?\b|c\.?r\.?a\.?|i\.?\s?e\.?\s?s\.?|ies\b|cep\b|c\.e\.p|ceip|cpi|cpeipso|eoi|e\.o\.i|colegio|escuela|escola|instituto de educacion|centro (publico|de educacion|integrado|rural|de formacion|de profesorado)|conservatori|seccion de educacion|aula|residencia escolar|colexio|cifp|cepa|cmd\b|cc\b|eh\b|grupo (municipal|politico|mixto)|entidades colaboradoras|vicerrectorado|universidad senior)")
NIF_ENTIDAD = set("ABGPVFJNHCDEUW")  # sin R (congregaciones religiosas)  # letras de NIF de personas jurídicas distintas de los órganos (S)


TIPOS_ADMINISTRACION = {"MN", "CA", "AY", "DP", "CI", "CO", "MC", "EM", "AM", "AG", "ZZ", "FS", ""}


def tipo_normalizado(u, ambito, es_raiz):
    n = norm(u["nombre"])
    if es_raiz and ambito == "autonomico":
        return "ciudad_autonoma" if n.startswith("ciudad autonoma") else "comunidad_autonoma"
    if ambito in ("otras_instituciones", "autonomico", "estatal") and INSTITUCION_RE.search(n):
        return "institucion_estatutaria"
    for t, rx in NOMBRE_RE:
        if rx.search(n):
            return t
    te = u["tipo_ent"]
    if es_raiz or te not in TIPOS_ADMINISTRACION:  # los tipos de administración se heredan: solo valen en la raíz
        t = TIPO_ENT.get(te, "")
        if t and t != "fondo_sin_personalidad":
            return t
    l = u["nif"][:1].upper()
    if l in "AB":
        return "sociedad_mercantil"
    if l == "G":
        return "fundacion"
    if l == "P" and not es_raiz:
        return "organismo_local"
    if l == "Q":
        return "organismo_publico"
    if ambito == "otras_instituciones":
        return "institucion_estatutaria"
    if u["edp"] == u["id"]:
        return "entidad_derecho_publico"
    return "otro_ente_publico"


# --------------------------------------------------------------------------- INVENTE
DGCL_A_INE = {"10": "11", "11": "12", "12": "13", "13": "14", "14": "15", "15": "16", "16": "17", "17": "10"}
FORMA_A_TIPO = {1: "consorcio", 2: "entidad_derecho_publico", 3: "entidad_gestora_seguridad_social",
                4: "entidad_publica_empresarial", 5: "fondo_sin_personalidad", 6: "fundacion",
                7: "organismo_autonomo", 8: "organismo_autonomo", 9: "organismo_autonomo",
                11: "otra_institucion_sin_lucro", 12: "sociedad_mercantil", 13: "universidad", 14: "agencia",
                15: "mutua_colaboradora_ss", 19: "autoridad_independiente", 20: "entidad_derecho_publico"}
NIF_ES = re.compile(r"^[A-Z]\d{7}[0-9A-J]$")


def load_invente(raw):
    p = raw / "invente_entidades_filtros.json"
    if not p.exists():
        print("INVENTE no disponible: se omite", file=sys.stderr)
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    out = []
    for x in (data.get("EntidadesSPI", []) if isinstance(data, dict) else data):
        out.append({"codigoInvente": x.get("CodigoInvente", ""), "nombre": (x.get("DenominacionSocial") or "").strip(),
                    "forma": x.get("FormaJuridica_Codigo"), "forma_desc": (x.get("FormaJuridica_Descripcion") or "").strip(),
                    "nif": (x.get("NIF") or "").strip().upper(), "codigoDir3": (x.get("codigoDir3") or "").strip(),
                    "origen": (x.get("codigoOrigen") or "").strip()})
    print(f"INVENTE: {len(out)} entes", file=sys.stderr)
    return out


def ambito_invente(origen):
    """codigoOrigen: CCPPMMM + clase + nº (autonómico/local, CC en código DGCL) o letras (estatal)."""
    m = re.fullmatch(r"(\d{2})(\d{2})(\d{3})[A-Z]{2}\d+", origen)
    if not m:
        return ("estatal", "", "", "") if re.match(r"[A-Z]", origen) else ("", "", "", "")
    cc, pp, mmm = m.groups()
    cc = DGCL_A_INE.get(cc, cc)
    if pp == "00":
        return "autonomico", cc, "", ""
    return "local", cc, pp, (pp + mmm if mmm != "000" else "")


def merge_invente(inv, rows, ccaa):
    by_dir3 = {r["dir3"]: r for r in rows}
    by_nif = {}
    for r in rows:
        if r["nif"]:
            by_nif.setdefault(r["nif"], r)
    ayto = {r["municipio_ine"]: r["uid"] for r in rows if r["tipo"] == "ayuntamiento" and r["municipio_ine"]}
    ca_uid = {r["ccaa"]: r["uid"] for r in rows if r["tipo"] in ("comunidad_autonoma", "ciudad_autonoma") and r["criterio"] == "raiz"}
    n_match = n_new = n_ext = 0
    for x in inv:
        r = by_dir3.get(x["codigoDir3"]) or (by_nif.get(x["nif"]) if x["nif"] else None)
        if r:
            r["codigo_invente"], r["forma_juridica_invente"] = x["codigoInvente"], x["forma_desc"]
            r["fuente"] = "DIR3+INVENTE"
            n_match += 1
            continue
        if x["forma"] == 5:
            continue  # fondo sin personalidad jurídica: no puede ser empleador
        if x["nif"] and not NIF_ES.match(x["nif"]):
            n_ext += 1  # filial en el extranjero: no es empleo público en España
            continue
        amb, cc, pp, mun = ambito_invente(x["origen"])
        padre = ayto.get(mun, "") if mun else (ca_uid.get(cc, "") if amb == "autonomico" else "")
        rows.append({"uid": f"es-invente-{x['codigoInvente']}", "dir3": x["codigoDir3"], "nombre": x["nombre"],
                     "ambito": amb or "sin_determinar", "tipo": FORMA_A_TIPO.get(x["forma"], "otro_ente_publico"),
                     "tipo_dir3": "", "nif": x["nif"], "padre_uid": padre, "raiz_dir3": "", "ccaa": cc,
                     "provincia": pp, "municipio_ine": mun, "fecha_alta": "", "contacto": "", "criterio": "invente",
                     "fuente": "INVENTE", "codigo_invente": x["codigoInvente"], "forma_juridica_invente": x["forma_desc"]})
        n_new += 1
    print(f"INVENTE: {n_match} ya en DIR3, {n_new} nuevos, {n_ext} extranjeros omitidos", file=sys.stderr)


def main():
    units = {}
    for fname, ambito in FILES:
        p = RAW / fname
        if not p.exists():
            raise SystemExit(f"falta {fname}")
        n = 0
        for d in read_units(p):
            d["ambito"], d["fuente"] = ambito, fname
            units[d["id"]] = d
            n += 1
        print(f"{fname}: {n} unidades", file=sys.stderr)
    estados = Counter(u["estado"] for u in units.values())
    print("estados:", dict(estados), file=sys.stderr)
    units = {k: u for k, u in units.items() if u["estado"] in ("V", "T", "11", "14", "")}

    def ancestors(u):
        seen = {u["id"]}
        while u["sup"] and u["sup"] in units and u["sup"] not in seen:
            seen.add(u["sup"])
            u = units[u["sup"]]
            yield u

    def nif_ancestro(u):
        for a in ancestors(u):
            if a["nif"]:
                return a["nif"]
        return ""

    def parent(u):
        return units.get(u["sup"]) if u["sup"] != u["id"] else None

    # ------------------------------------------------------------ ¿qué unidades son empleadores?
    def motivo(u):
        if u["nivel"] == "0":
            return ""  # nodo raíz ficticio del fichero
        n = norm(u["nombre"])
        if u["nivel"] == "1":
            return "raiz" if u["nif"] or u["ambito"] != "otras_instituciones" else ("raiz" if not n.startswith("otros") else "")
        if NO_EMPLEADOR_RE.search(n):
            return ""
        mismo_nif = not u["nif"] or u["nif"] == nif_ancestro(u)
        if u["edp"] and u["edp"] == u["id"]:
            # DIR3 marca también áreas internas como raíz de EDP; con el mismo NIF se exige un nombre de ente
            if not mismo_nif or ENTIDAD_KW_RE.search(n) or any(rx.search(n) for _, rx in NOMBRE_RE):
                return "entidad_derecho_publico"
            return ""
        if mismo_nif:
            return ""
        l = u["nif"][:1].upper()
        if l in NIF_ENTIDAD:
            return "nif_persona_juridica"
        if l == "Q":  # organismos públicos... y también algunos órganos/centros: se exige otra señal
            p = parent(u)
            if u["tipo_ent"] and (not p or p["tipo_ent"] != u["tipo_ent"]) and u["tipo_ent"] not in ("MN", "CA", "ZZ", ""):
                return "nif_organismo_publico"
            if any(rx.search(n) for _, rx in NOMBRE_RE) or re.search(
                    r"^(agencia|instituto|ente |entidad|servicio (publico|navarro|vasco|andaluz|cantabro|de salud|riojano|gallego|madrileno|canario|aragones|extremeno|murciano|balear|valenciano|catala|de empleo)|patronato|organismo|tesoreria|museo nacional|centro (de investigaciones|superior de investigaciones)|consejo de seguridad nuclear|comision nacional|osakidetza|institut |agencia)", n):
                return "nif_organismo_publico"
        return ""

    for u in units.values():
        u["motivo"] = motivo(u)
    inv = load_invente(RAW)
    for x in inv:
        u = units.get(x["codigoDir3"])
        if u and not u["motivo"] and u["nivel"] != "0":
            u["motivo"] = "invente"
    ents = {k: u for k, u in units.items() if u["motivo"]}

    # ------------------------------------------------------------ territorio
    ccaa = {}
    for v in read_table(RAW / "dir3_ccaa.xlsx", 3):
        cod = v[0].zfill(2)
        ccaa[cod] = v[1]
        if len(v) > 3:
            ccaa.setdefault(v[3].zfill(2), v[1])
    provs = {}
    for v in read_table(RAW / "dir3_provincias.xlsx", 3):
        provs[v[0].zfill(2)] = (v[1], v[2].zfill(2))
    munis = {}
    for v in read_table(RAW / "dir3_localidades.xlsx", 4):
        if re.fullmatch(r"\d{1,2}", v[0]) and re.fullmatch(r"\d{1,4}", v[2]):
            p, l = v[1].zfill(2), v[2].zfill(4)
            munis.setdefault(p + l[:3], v[3])
    print(f"territorio: {len(ccaa)} CCAA, {len(provs)} provincias, {len(munis)} localidades", file=sys.stderr)

    rows = []
    for k, u in ents.items():
        amb = u["ambito"]
        e = {"uid": f"es-dir3-{k}", "dir3": k, "nombre": u["nombre"], "ambito": amb,
             "tipo": tipo_normalizado(u, amb, u["motivo"] == "raiz"), "tipo_dir3": u["tipo_ent"], "nif": u["nif"],
             "padre_uid": "", "raiz_dir3": u["raiz"], "ccaa": "", "provincia": "", "municipio_ine": "",
             "fecha_alta": u["alta"], "contacto": u.get("contacto", ""), "criterio": u["motivo"], "fuente": "DIR3",
             "codigo_invente": "", "forma_juridica_invente": ""}
        for a in ancestors(u):
            if a["id"] in ents:
                e["padre_uid"] = f"es-dir3-{a['id']}"
                break
        m = re.fullmatch(r"L01(\d{5})\d", k)
        if m:
            e["municipio_ine"] = m.group(1)
            e["tipo"] = "ayuntamiento"
        p = u.get("prov", "") or (m.group(1)[:2] if m else "")
        if re.fullmatch(r"\d{1,2}", p):
            e["provincia"] = p.zfill(2)
            e["ccaa"] = provs.get(e["provincia"], ("", ""))[1]
        if amb == "autonomico":
            r = re.fullmatch(r"A(\d{2})\d+", u["raiz"] or k)
            if r:
                e["ccaa"] = r.group(1)
        rows.append(e)
    merge_invente(inv, rows, ccaa)
    rows.sort(key=lambda r: (r["ambito"], r["dir3"]))

    cols = list(rows[0].keys())
    with open(OUT / "empleadores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)

    with open(OUT / "territorio.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["uid", "nivel", "codigo_ine", "nombre", "padre_uid"])
        for c, n in sorted(ccaa.items()):
            w.writerow([f"es-ine-ccaa-{c}", "ccaa", c, n, ""])
        for c, (n, ca) in sorted(provs.items()):
            w.writerow([f"es-ine-prov-{c}", "provincia", c, n, f"es-ine-ccaa-{ca}"])
        for c, n in sorted(munis.items()):
            w.writerow([f"es-ine-mun-{c}", "municipio", c, n, f"es-ine-prov-{c[:2]}"])

    with open(OUT / "relaciones.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["origen", "relacion", "destino"])
        for r in rows:
            if r["padre_uid"]:
                w.writerow([r["uid"], "depende_de", r["padre_uid"]])
            if r["municipio_ine"]:
                w.writerow([r["uid"], "ubicado_en", f"es-ine-mun-{r['municipio_ine']}"])
            elif r["provincia"]:
                w.writerow([r["uid"], "ubicado_en", f"es-ine-prov-{r['provincia']}"])
            elif r["ccaa"]:
                w.writerow([r["uid"], "ubicado_en", f"es-ine-ccaa-{r['ccaa']}"])

    hijos = defaultdict(list)
    for r in rows:
        hijos[r["padre_uid"]].append(r)
    def nodo(r):
        d = {c: r[c] for c in ("uid", "nombre", "tipo", "nif", "ccaa", "provincia", "municipio_ine") if r[c]}
        if hijos.get(r["uid"]):
            d["dependientes"] = [nodo(h) for h in hijos[r["uid"]]]
        return d
    arbol = defaultdict(list)
    for r in hijos[""]:
        arbol[r["ambito"]].append(nodo(r))
    (OUT / "empleadores.json").write_text(json.dumps(arbol, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    c = Counter((r["ambito"], r["tipo"]) for r in rows)
    with open(OUT / "conteos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["ambito", "tipo", "n"])
        for (a, t), n in sorted(c.items(), key=lambda x: (x[0][0], -x[1])):
            w.writerow([a, t, n])
        w.writerow(["TOTAL", "", len(rows)])

    ucols = ["id", "nombre", "ambito", "nivel_admon", "tipo_ent", "nivel", "sup", "raiz", "edp_flag", "edp",
             "estado", "alta", "nif", "prov", "motivo"]
    with gzip.open(OUT / "unidades.csv.gz", "wt", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ucols, extrasaction="ignore", restval=""); w.writeheader()
        for k in sorted(units):
            w.writerow(units[k])
    print(f"unidades vigentes: {len(units)} | empleadores: {len(rows)}", file=sys.stderr)


if __name__ == "__main__":
    main()
