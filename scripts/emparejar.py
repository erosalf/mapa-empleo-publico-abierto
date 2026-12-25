"""Asigna a cada disposición del BOE la entidad del inventario que la emite.

Estrategia, de más a menos precisa:
1. Órgano del título («del Ayuntamiento de X (Provincia)», «de la Universidad de Y»...) contra los nombres del inventario,
   usando el municipio y la provincia para desambiguar.
2. Nombre de una entidad del ámbito del departamento contenido en el título (la coincidencia más larga).
3. El propio departamento del sumario (ministerio, comunidad autónoma, institución).
"""
import re
from collections import defaultdict
from comun import norm, variantes_lugar, leer_csv, RAIZ

LOCAL_PREF = r"(ayuntamiento|concello|ajuntament|udala|diputacion provincial|diputacion foral|diputacion|cabildo insular|consell insular|consell comarcal|comarca|mancomunidad|mancomunitat|consorcio|consorci|area metropolitana|entidad local menor|junta vecinal|instituto municipal|patronato municipal|organismo autonomo|agencia|empresa|fundacion|sociedad|universidad)"


VACIAS = {"de", "del", "la", "el", "los", "las", "y", "i", "d'", "l'", "e", "da", "do", "a"}


def toks(s):
    return set(norm(s).split()) - VACIAS


def parecido(a, b):
    if not a or not b:
        return 0
    i = len(a & b)
    j = i / len(a | b)
    c = i / min(len(a), len(b)) if min(len(a), len(b)) >= 3 else 0
    return max(j, 0.9 * c)


def mejor(t, candidatos, umbral):
    best, sb = None, 0
    for tk, u in candidatos:
        v = parecido(t, tk)
        if v > sb:
            best, sb = u, v
    return best if sb >= umbral else None


def partes(org):
    """Divide 'Ayuntamiento de X (Prov), Organismo Autónomo Y' por comas fuera de paréntesis."""
    out, prof, cur = [], 0, ""
    for ch in org:
        prof += (ch == "(") - (ch == ")")
        if ch == "," and prof == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return [x for x in out if x]


def variantes_barra(texto):
    """'Diputación de Alacant/Alicante' -> ['Diputación de Alacant', 'Diputación de Alicante']."""
    m = re.match(r"^(.*?)(\S+)/(\S+)(.*)$", texto or "")
    return [m.group(1) + m.group(2) + m.group(4), m.group(1) + m.group(3) + m.group(4)] if m else []


class Emparejador:
    def __init__(self, data=RAIZ / "data"):
        self.ent = {r["uid"]: r for r in leer_csv(data / "empleadores.csv")}
        terr = leer_csv(data / "territorio.csv")
        self.prov_de_nombre = {}
        for t in terr:
            if t["nivel"] == "provincia":
                for v in variantes_lugar(t["nombre"]):
                    self.prov_de_nombre[v] = t["codigo_ine"]
        for v, p in {"alava": "01", "araba": "01", "gipuzkoa": "20", "bizkaia": "48", "baleares": "07", "islas baleares": "07",
                     "la coruna": "15", "lerida": "25", "gerona": "17", "orense": "32", "la rioja": "26", "alicante": "03",
                     "castellon": "12", "valencia": "46", "tenerife": "38", "santa cruz de tenerife": "38"}.items():
            self.prov_de_nombre[v] = p
        self.ccaa_nombre = {t["codigo_ine"]: t["nombre"] for t in terr if t["nivel"] == "ccaa"}
        mun_nombre = {t["codigo_ine"]: t["nombre"] for t in terr if t["nivel"] == "municipio"}
        self.por_nombre = defaultdict(set)
        self.ayto_por_mun = defaultdict(set)  # nombre municipio normalizado -> uids de ayuntamiento
        for uid, e in self.ent.items():
            self.por_nombre[norm(e["nombre"])].add(uid)
            for v in variantes_barra(e["nombre"]):
                self.por_nombre[norm(v)].add(uid)
            m = re.search(r"\(([A-Z][A-Za-z0-9]{1,12})\)\s*$", e["nombre"])
            if m and e["ambito"] != "local":
                self.por_nombre[norm(m.group(1))].add(uid)
            if e["tipo"] == "ayuntamiento":
                nombres = set()
                if e["municipio_ine"] in mun_nombre:
                    nombres |= variantes_lugar(mun_nombre[e["municipio_ine"]])
                mm = re.match(r"(?:Ayuntamiento|Ajuntament|Concello|Udala) (?:de |d'|del )?(.*)$", e["nombre"])
                if mm:
                    nombres |= variantes_lugar(mm.group(1))
                for n in nombres:
                    self.ayto_por_mun[n].add(uid)
                    self.ayto_por_mun["~" + n.replace(" ", "")].add(uid)
        # candidatos por ámbito para la búsqueda por subcadena
        self.por_ambito = defaultdict(list)
        for uid, e in self.ent.items():
            n = norm(e["nombre"])
            if len(n) >= 12 and e["ambito"] != "local":
                self.por_ambito[(e["ambito"], e["ccaa"] if e["ambito"] == "autonomico" else "")].append((n, uid))
        for k in self.por_ambito:
            self.por_ambito[k].sort(key=lambda x: -len(x[0]))
        self.ministerios = {norm(e["nombre"]): uid for uid, e in self.ent.items() if e["tipo"] == "ministerio"}
        self.salud = {e["ccaa"]: uid for uid, e in self.ent.items() if e["tipo"] == "servicio_de_salud" and e["ambito"] == "autonomico"}
        self.local_por_prov = defaultdict(list)
        self.ccaa_de_prov = {t["codigo_ine"]: t["padre_uid"][-2:] for t in terr if t["nivel"] == "provincia"}
        for uid, e in self.ent.items():
            if e["ambito"] == "local" and e["tipo"] not in ("ayuntamiento", "entidad_local_menor"):
                clave = e["provincia"] or "cc" + e["ccaa"]
                self.local_por_prov[clave].append((toks(e["nombre"]), uid))
        self.hijos = defaultdict(list)
        for uid, e in self.ent.items():
            if e["padre_uid"]:
                self.hijos[e["padre_uid"]].append((toks(e["nombre"]), uid))
        self.elm = defaultdict(set)
        for uid, e in self.ent.items():
            if e["tipo"] == "entidad_local_menor":
                self.elm[norm(e["nombre"].split(",")[0])].add(uid)
        self.univ = [(toks(e["nombre"]), uid) for uid, e in self.ent.items() if e["tipo"] == "universidad"]
        self.ccaa_raiz = {e["ccaa"]: uid for uid, e in self.ent.items() if e["tipo"] in ("comunidad_autonoma", "ciudad_autonoma")}

    # --- utilidades
    def provincia_en(self, texto):
        m = re.search(r"\(([^()]+)\)", texto)
        return self.prov_de_nombre.get(norm(m.group(1))) if m else None

    @staticmethod
    def organo(titulo):
        """Texto del órgano emisor en el título del BOE."""
        t = re.sub(r"^\s*(Resoluci[oó]n|Anuncio|Acuerdo|Orden|Decreto|Edicto|Correcci[oó]n de errores)[^,]*,\s*", "", titulo)
        t = re.sub(r"^de \d{1,2} de \w+( de \d{4})?,\s*", "", t)
        m = re.match(r"(?:del|de la|de los|de las|de l'|de)\s+(.+?)(?:,\s*(?:por|referente|relativ|sobre|de correcci|en relaci|mediante|que|de convocatoria|de las bases|de la convocatoria)|\s+por (?:la|el) que|\.$|$)", t)
        return m.group(1).strip() if m else ""

    def _elige(self, uids, prov=None):
        uids = set(uids)
        cc = getattr(self, "_ccaa_ctx", None)
        if cc and len(uids) > 1:
            f = {u for u in uids if self.ent[u]["ccaa"] == cc}
            uids = f or uids
        if prov and len(uids) > 1:
            f = {u for u in uids if self.ent[u]["provincia"] == prov}
            uids = f or uids
        if len(uids) == 1:
            return next(iter(uids)), "exacto"
        return (sorted(uids)[0], "ambiguo") if uids else (None, "")

    def departamento(self, dep):
        d = norm(dep)
        if d in self.ministerios:
            return self.ministerios[d]
        if d.startswith("ministerio"):
            for n, u in self.ministerios.items():
                if n.startswith(d) or d.startswith(n):
                    return u
        if any(x in d for x in ("comunidad", "comunitat", "ciudad de", "ciudad autonoma", "region de", "principado", "illes", "pais vasco", "cataluna", "galicia", "andalucia", "aragon", "canarias", "cantabria", "extremadura", "navarra", "rioja", "castilla")):
            for cc, nombre in self.ccaa_nombre.items():
                if any(v and v in d for v in variantes_lugar(nombre)):
                    return self.ccaa_raiz.get(cc)
        u = self.por_nombre.get(d)
        if u and len(u) == 1:
            return next(iter(u))
        if d.startswith("ministerio"):  # ministerios de estructuras anteriores: el más parecido
            td = set(d.split()) - {"ministerio", "de", "y", "del", "la", "el", "para", "los", "las"}
            mejor = max(self.ministerios.items(), key=lambda kv: len(td & set(kv[0].split())), default=None)
            if mejor and td & set(mejor[0].split()):
                return mejor[1]
        return None

    def _uno_local(self, texto, prov):
        r = self._uno_local1(texto, prov)
        if not r[0]:
            for v in variantes_barra(re.sub(r"\s*\([^)]*\)", "", texto)):
                r = self._uno_local1(v, prov)
                if r[0]:
                    break
        return r

    def _uno_local1(self, texto, prov):
        on = norm(texto)
        m = re.match(r"(?:ayuntamiento) (?:de la anteiglesia de |de la villa de |de |d'|del |de la |de los |de las )?(.+)$", on)
        if m:
            cand = self.ayto_por_mun.get(m.group(1)) or self.ayto_por_mun.get(re.sub(r"^(de |d'|del )", "", m.group(1))) \
                or self.ayto_por_mun.get("~" + m.group(1).replace(" ", ""))
            if cand and not prov:  # sin provincia entre paréntesis suele ser capital de provincia
                prov = self.prov_de_nombre.get(m.group(1))
            if cand:
                u, how = self._elige(cand, prov)
                return u, "ayuntamiento_" + how
        m = re.match(r"(?:entidad de ambito territorial inferior al municipio|entidad local autonoma|entidad local menor|junta vecinal|concejo|entidad municipal descentralizada) (?:de |del |d'|de la )?(.+)$", on)
        if m and m.group(1) in self.elm:
            u, how = self._elige(self.elm[m.group(1)], prov)
            return u, "elm_" + how
        m = re.match(r"ciudad (?:autonoma )?de (ceuta|melilla)$", on)
        if m:
            return self.ccaa_raiz.get("18" if m.group(1) == "ceuta" else "19"), "ciudad_autonoma"
        if on in self.por_nombre:
            u, how = self._elige(self.por_nombre[on], prov)
            return u, "local_" + how
        if prov:
            u = mejor(toks(texto), self.local_por_prov[prov] + self.local_por_prov["cc" + self.ccaa_de_prov.get(prov, "")] + self.local_por_prov["cc"], 0.65)
            if u:
                return u, "local_parecido"
        return None, ""

    def _local(self, org, prov_def=None):
        prov = self.provincia_en(org) or prov_def
        ps = partes(org)
        u, how = self._uno_local(ps[0], prov)
        if u and len(ps) > 1:
            resto = ", ".join(ps[1:])
            h = mejor(toks(resto), self.hijos.get(u, []), 0.5)
            if h:
                return h, "dependiente_de_" + how.split("_")[0]
            return u, how + "_padre"
        if not u and len(ps) > 1:  # 'Patronato X, del Ayuntamiento de Y'
            u, how = self._uno_local(ps[-1], prov)
        return u, how

    def __call__(self, it):
        titulo, dep = it["titulo"] or "", it["departamento"] or ""
        org = self.organo(titulo)
        prov = self.provincia_en(org)
        on = norm(org)
        if on and "administracion local" in norm(dep):
            u, how = self._local(org)
            if u:
                return u, how, org
        if on and "universidad" in norm(dep):
            u = (self._elige(self.por_nombre[on])[0] if on in self.por_nombre else None) or mejor(toks(org), self.univ, 0.6)
            if u:
                return u, "universidad", org
        # 1. órgano
        if on:
            if on in self.por_nombre:
                u, how = self._elige(self.por_nombre[on], prov)
                return u, "organo_" + how, org
        # 2. subcadena dentro del ámbito del departamento
        dn = norm(dep)
        tn = norm(titulo)
        dep_uid = self.departamento(dep)
        claves = []
        if dep_uid:
            e = self.ent[dep_uid]
            claves.append((e["ambito"], e["ccaa"] if e["ambito"] == "autonomico" else ""))
        elif "universidad" in dn:
            claves.append(("universidades", ""))
        elif "administracion local" not in dn:
            claves += [("otras_instituciones", ""), ("estatal", "")]
        for k in claves:
            for n, u in self.por_ambito.get(k, []):
                if n in tn and n != norm(self.ent[dep_uid]["nombre"] if dep_uid else ""):
                    return u, "subcadena", org
        if on and "administracion local" in dn:  # entes locales que no son ayuntamientos
            mejores = [(n, u) for n, us in self.por_nombre.items() if len(n) >= 12 and n in on for u in us if self.ent[u]["ambito"] == "local"]
            if mejores:
                nmax = max(len(n) for n, _ in mejores)
                u, how = self._elige([u for n, u in mejores if len(n) == nmax], prov)
                return u, "local_" + how, org
        # 3. departamento (en CCAA, lo sanitario va al servicio de salud)
        if dep_uid and self.ent[dep_uid]["tipo"] in ("comunidad_autonoma", "ciudad_autonoma") and \
                re.search(r"sanitari|estatutari|salud|hospital|osakidetza|atencion primaria|gerencia de area", tn):
            u = self.salud.get(self.ent[dep_uid]["ccaa"])
            if u:
                return u, "servicio_salud", org
        if dep_uid:
            return dep_uid, "departamento", org
        return None, "sin_entidad", org


    # ---------- boletines autonómicos y provinciales ----------
    LOCALES = re.compile(r"^(ayuntamiento|concello|ajuntament|udala|diputacion|deputacion|cabildo|consell insular|consell comarcal|comarca|"
                         r"mancomunidad|mancomunitat|consorcio|consorci|entidad local|entitat municipal|junta vecinal|concejo|"
                         r"area metropolitana|agrupacion|patronato|instituto municipal|organismo autonomo local|empresa municipal|"
                         r"sociedad municipal|fundacion municipal|gerencia municipal|cuadrilla|parzonería|batzar|anteiglesia)")

    def regional(self, organismo, titulo, ccaa, provincia=None):
        """Entidad emisora de una publicación de un boletín autonómico o provincial.
        organismo: emisor declarado por el boletín (puede venir vacío); ccaa/provincia: contexto del boletín."""
        self._ccaa_ctx = ccaa
        try:
            return self._regional(organismo or "", titulo or "", ccaa, provincia)
        finally:
            self._ccaa_ctx = None

    def _regional(self, organismo, titulo, ccaa, provincia):
        provs = [p for p, c in self.ccaa_de_prov.items() if c == ccaa]
        prov = provincia or (provs[0] if len(provs) == 1 else None)
        org = organismo.strip()
        if not org or re.match(r"^(universidades|administracion local|entidades locales|otras entidades|otros organismos|otras administraciones|anuncios)", norm(org)):
            org = self.organo(titulo) or org
        on = norm(org)
        if on and (self.LOCALES.match(on) or self.LOCALES.match(norm(self.organo(titulo)))):
            for cand in (org, self.organo(titulo)):
                if cand:
                    u, how = self._local(cand, prov)
                    if u:
                        return u, how, cand
            return None, "sin_entidad", org
        tn = norm(f"{org} {titulo}")
        if "universidad" in on or (not on and "universidad" in tn):
            u = (self._elige(self.por_nombre[on])[0] if on in self.por_nombre else None) or mejor(toks(org or titulo), self.univ, 0.6)
            if u:
                return u, "universidad", org
        if on in self.por_nombre:
            u, how = self._elige(self.por_nombre[on])
            if self.ent[u]["ambito"] != "local" or not ccaa:
                return u, "organo_" + how, org
        for n, u in self.por_ambito.get(("autonomico", ccaa), []):
            if n in tn and self.ent[u]["tipo"] not in ("comunidad_autonoma", "ciudad_autonoma"):
                return u, "subcadena", org
        if re.search(r"sanitari|estatutari|salud|hospital|osakidetza|atencion primaria|gerencia de area|sergas|sescam|sacyl|ib salut", tn) and ccaa in self.salud:
            return self.salud[ccaa], "servicio_salud", org
        if ccaa in self.ccaa_raiz:
            return self.ccaa_raiz[ccaa], "comunidad", org
        return None, "sin_entidad", org

    # ---------- CIDO (Diputació de Barcelona) ----------
    # CIDO declara siempre el organismo convocante, y no solo publica procesos de la Generalitat: también estatales, de
    # universidades, centros de investigación, consorcios y fundaciones. Por eso, si el organismo no se reconoce se deja
    # sin entidad, en vez de asignarlo a la Generalitat (o al ICS si el texto menciona un hospital).
    CIDO_ALIAS = {  # organismo (norm) -> uid del inventario, cuando los nombres no se parecen lo suficiente
        "barcelona supercomputing center centro nacional de supercomputacion": "es-dir3-EA0041150",
        "universidad oberta de catalunya": "es-dir3-A09019026",
        "universidad de vic": "es-dir3-U06000001",
        "institut de bioenginyeria de catalunya": "es-dir3-A09019059",
        "ineco": "es-dir3-EA0003340",
        "renfe": "es-dir3-EA0003337", "epe renfe operadora": "es-dir3-EA0003337",
        "administrador de infrastructuras ferroviarias alta velocidad": "es-dir3-EA0008223",
        "consejo superior de investigaciones cientificas": "es-dir3-EA0041268",
        "conselh generau d'aran": "es-dir3-L06090018",
        "tecnologias y servicios agrarios sa": "es-dir3-EA0023301", "empresa de transformacion agraria": "es-dir3-EA0023645",
        "fundacio i2cat": "es-dir3-A09020045",
        "institut ramon llull": "es-invente-INV00001343",
        "hospital clinic de barcelona": "es-dir3-A09017505",
        "fundacio institut d'investigacio i innovacio parc tauli": "es-invente-INV00002770",
        "institut catala de paleoecologia humana i evolucio social": "es-dir3-A09039452",
        "institut de recerca biomedica de lleida": "es-dir3-A09006477",
    }
    CIDO_ICS = re.compile(r"institut catala de la salut|hospital universitari (germans trias|vall d'hebron|de bellvitge|de girona doctor|"
                          r"arnau de vilanova|de tarragona joan)")

    def cido(self, organismo, titulo, ccaa="09"):
        """Como regional(), pero sin atribuir a la Generalitat ni al ICS lo que CIDO declara de otro organismo."""
        u, how, org = self.regional(organismo, titulo, ccaa)
        on = norm(organismo)
        if on.startswith("universidad internacional de catalunya"):  # privada; no es la Menéndez Pelayo
            return None, "sin_entidad", org
        if how not in ("comunidad", "servicio_salud") or not on:
            return u, how, org
        if how == "servicio_salud" and self.CIDO_ICS.search(on):
            return u, how, org
        ps = partes(organismo)
        generalitat = norm(ps[0]) == "generalitat de catalunya"
        for p in reversed(ps[1:] if generalitat else ps):
            v = self._cido_parte(p)
            if v:
                return v, "cido_organismo", org
        if norm(ps[0]).startswith("ministerio"):
            v = self.departamento(ps[0])
            return (v, "cido_ministerio", org) if v else (None, "sin_entidad", org)
        if generalitat or on.startswith("departament "):
            return self.ccaa_raiz[ccaa], "comunidad", org
        return None, "sin_entidad", org

    def _cido_parte(self, texto):
        n = norm(texto)
        if n in self.CIDO_ALIAS:
            return self.CIDO_ALIAS[n]
        if len(n) < 5:  # formas jurídicas sueltas tras partir por comas: «SA», «SME», «MP»
            return None
        if not hasattr(self, "_cido_cand"):
            self._cido_cand = [(toks(e["nombre"]), uid) for uid, e in self.ent.items()
                               if e["ambito"] in ("estatal", "universidades", "otras_instituciones") or e["ccaa"] == "09"]
            self._cido_uids = {uid for _, uid in self._cido_cand}
        exactos = self.por_nombre.get(n, set()) & self._cido_uids
        if len(exactos) == 1:
            return next(iter(exactos))
        t = toks(texto)
        if len(t) < 3:
            return None
        puntos = sorted(((len(t & c) / len(t | c), u) for c, u in self._cido_cand if t & c), reverse=True)[:2]
        if puntos and puntos[0][0] >= 0.75 and (len(puntos) < 2 or puntos[0][0] > puntos[1][0]):
            return puntos[0][1]
        return None
