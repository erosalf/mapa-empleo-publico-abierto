#!/usr/bin/env python3
"""Genera los datos de la web (web/datos/) a partir de data/.

- meta.json: diccionarios, territorio, cobertura, puestos y descripción de pub.bin.
- pub.b64.txt: todas las publicaciones (BOE, diarios autonómicos, BOP y webs), en columnas binarias little-endian,
  ordenadas por fecha, codificadas en base64. Ver meta.json > bin.
- textos/NNN.json: texto corto y enlace de cada publicación, en trozos de TROZO filas (se cargan bajo demanda).
- entidades.json: una entidad por línea. fichas.json: detalle de cada entidad (se carga al abrir una ficha).
- examenes.json: fechas de examen anunciadas en el BOE (data/fechas/examenes.csv), enlazadas a su fila.
"""
import array, base64, csv, gzip, io, subprocess, urllib.parse, datetime, glob, json, os, re, shutil, sys, unicodedata
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fechas.plazos import plazo as calc_plazo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RAIZ, 'data')
OUT = os.path.join(RAIZ, 'web', 'datos')
TROZO = 5000
DIA0 = datetime.date(2021, 1, 1)
csv.field_size_limit(10**8)


def leer(nombre):
    with open(os.path.join(DATA, nombre), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def sin_acentos(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')


# Familias profesionales: primera regla que encaja (texto sin acentos; castellano, catalán y gallego).
FAMILIAS = [
    ('docencia_universitaria', r'catedratic|profesor(a|es)? titular|profesor(a)? contratad|ayudante doctor|cuerpos docentes universitarios|area de conocimiento|professor(a)? (agregat|lector|associat)'),
    ('policia_seguridad', r'polic|agente de movilidad|vigilant|guardia urbana|seguridad ciudadana|subinspector|mosso|ertzain|agent civic|agente de seguridad|seguretat'),
    ('bomberos_emergencias', r'bomber|extincion de incendios|salvamento|proteccion civil|emergencia|agent rural|agente forestal|bombeir'),
    ('sanidad', r'enfermer|infermer|medic[oa]|metge|facultativ|sanitari|fisioterap|terapeuta|logoped|matron|llevador|farmac|odontolog|auxiliar de enfermeria|tcae|tcai|celador|zelador|veterinari|psicolog[oa] clinic|tecnic(o)? superior sanitari|tecnic(o)? en cures|geriatri|gerocultor|auxiliar d.infermeria|especialista en'),
    ('educacion_infancia', r'maestr|mestre|educador(a)? infantil|escuela infantil|escola bressol|llar d.infants|jardin de infancia|guarderia|escola de musica|escuela de musica|conservatori|docent|monitor|professor|profesor|vetllador|educacion especial'),
    ('servicios_sociales', r'trabajador(a)? social|treballador(a)? social|traballador(a)? social|educador(a)? social|psicolog|servicios sociales|serveis socials|agente de igualdad|agent d.igualtat|ayuda a domicilio|treballador(a)? familiar|auxiliar de hogar|integrador|desarrollo local|desenvolupament local|agente de empleo|orientador|insercio|insercion'),
    ('informatica', r'informatic|programador|sistemas de informacion|sistemes d.informacio|tecnologias de la informacion|tecnologies de la informacio|analista|\btic\b|telecomunicac|ciberseguretat|ciberseguridad'),
    ('habilitados_nacionales', r'secretari[oa]?-?intervent|secretaria de entrada|secretaria de clase|interventor|intervencio|tesorer|tresorer|habilitacion de caracter nacional|habilitacio'),
    ('ingenieria_arquitectura', r'arquitect|ingenier|enginyer|enxe[nñ]eir|aparejador|delineant|topograf|urbanis|medi ambient|medio ambiente|medioambient|laboratori|agronom|geolog|quimic|biolog'),
    ('deporte_cultura_turismo', r'deport|esport|socorrist|\bcultura|museu|museo|turism|animador|dinamitzador|dinamizador|juventud|joventut|bibliotec|arxiv|archiv|normalitzacio linguistica|tecnic de cultura'),
    ('justicia', r'carrera judicial|\bjuez|fiscal|letrado de la administracion de justicia|tramitacion procesal|auxilio judicial|gestion procesal|jutjat'),
    ('oficios_mantenimiento', r'\boficial|\bpeon|\bpeo\b|operari|conductor|xofer|jardiner|limpiez|neteja|electricist|fontaner|lampista|albanil|paleta|mecanic|carpinter|pintor|sepulturer|mantenimiento|manteniment|brigada|servicios multiples|serveis|servicios varios|encargad|encarregat|capataz|cocin|cuiner|conserje|conserge|ordenan[cz]a|subaltern|notificador|vigilancia'),
    ('administracion_general', r'administrati|tecnic|gestio|auxiliar admin|registro|recaudac|economist|juridic|letrad|lletrat|abogad|advocat|recursos humanos|recursos humans|comptab|contab|cap de|jefe de|director|directora|gerent|alta direcci'),
    ('fuerzas_armadas', r'fuerzas armadas|militar|guardia civil|ejercito'),
]
FAMILIAS_RE = [(k, re.compile(p)) for k, p in FAMILIAS]

CORTES = re.compile(r'\s*(,| de la plantilla| perteneciente| adscrit| a cubrir| mediante| per cobrir| por el sistema| pel sistema| en turno| vacante| incluid| encuadrad| de la oferta| en regimen| en r[eè]gim| con caracter| amb car[aà]cter| \(| grupo | subgrupo | escala | al servei| a la | al | del servei| per a | para | de l.[AÀ]rea| de la Ger[eè]ncia| -)')
GENERICOS = re.compile(r'^(trabajo|treball|acceso|ingreso|turno|sistema|promocion|plazas?|places|las? |los |els |personal laboral fijo$|funcionari|igual categoria|la escala|la categoria|varias|diversas)')
# Título que anuncia fecha, hora o lugar de un ejercicio (castellano, catalán, gallego y valenciano)
ANUNCIA_EXAMEN = re.compile(r'\b(fechas?|data|lugar|lloc|hora|dia|celebracion|celebracio|llamamiento|crida|convoca(?:toria)? (?:a|als) (?:los |las |les |as |os )?(?:aspirantes|persones|personas|opositor))\b'
                            r'[^.]{0,80}\b(ejercicios?|exercicis?|exercicios?|pruebas?|probas?|examen|entrevista)\b'
                            r'|\b(ejercicios?|exercicis?|exercicios?|pruebas?|probas?)\b[^.]{0,40}\b(fecha|data|lugar|lloc|se celebrara|tendra lugar)\b')
PLAZA_TIT = re.compile(r'(?:\bplazas? de|\bplaza de|\bpla[çc](?:a|es) d[e\']|\bprazas? de|\bllocs? de treball de)\s*(.{3,90})', re.I)


def familia(texto):
    t = re.sub(r'/(as|os|a|o|es)\b', '', sin_acentos(texto))
    for k, r in FAMILIAS_RE:
        if r.search(t):
            return k
    return ''


def limpiar_puesto(p):
    p = re.sub(r'^\d+\s+', '', p.strip())
    p = CORTES.split(p)[0]
    p = re.sub(r'/(as|os|a|o|es)\b', '', p).replace('(a)', '').strip(' .;:»«"\'')
    p = re.sub(r'\s+', ' ', p)
    if len(p) < 3 or len(p) > 70 or 'debe decir' in p or GENERICOS.match(sin_acentos(p)):
        return ''
    return p[:1].upper() + p[1:].lower()


def puesto(plazas, titulo):
    """Puesto convocado: el primero del texto de plazas o, si no hay, el que nombra el título."""
    if plazas:
        return limpiar_puesto(plazas.split(' | ')[0])
    m = PLAZA_TIT.search(titulo or '')
    return limpiar_puesto(m.group(1)) if m else ''


# Normalización de los campos de CIDO (en catalán) a los códigos del BOE
CIDO_SISTEMA = {'Concurs o valoració de mèrits': 'concurso', 'Concurs oposició o valoració de mèrits i prova': 'concurso-oposicion',
                'Oposició o prova': 'oposicion', 'Lliure designació': 'libre_designacion'}
CIDO_PERSONAL = {'Laboral temporal': ('laboral', 'temporal'), 'Laboral': ('laboral', ''), 'Funcionari interí': ('funcionario', 'temporal'),
                 'Funcionari': ('funcionario', ''), 'Interí o temporal': ('', 'temporal'), 'Estatutari fix': ('estatutario', 'fijo'),
                 'Estatutari temporal': ('estatutario', 'temporal'), 'Alta direcció': ('alta_direccion', '')}
TEMPORAL = re.compile(r'interin|interi\b|temporal|bolsa|borsa|sustituc|substituc|acumulacion de tareas|programa de caracter temporal|eventual')
FIJO = re.compile(r'de carrera|laboral fij|personal fij|\bfix|en propiedad|estabiliz|estabilitz')


def grupo_cido(g):
    if not g or g.startswith('Sense'):
        return ''
    if g.startswith('Agrupacions'):
        return 'AP'
    return g.split(' ')[0]


# Códigos de provincia del NIF de personas jurídicas (los dos dígitos tras la letra) -> provincia INE.
NIF_EXTRA = {'53': '03', '54': '03', '57': '07', '58': '08', '59': '08', '60': '08', '61': '08', '62': '08', '63': '08',
             '64': '08', '65': '08', '66': '08', '68': '08', '70': '15', '71': '20', '72': '11', '73': '30', '74': '33',
             '75': '38', '76': '35', '77': '45', '78': '28', '79': '28', '80': '28', '81': '28', '82': '28', '83': '28',
             '84': '28', '85': '28', '86': '28', '87': '28', '88': '28', '90': '41', '91': '41', '92': '29', '93': '29',
             '94': '36', '95': '48', '96': '46', '97': '46', '98': '46', '99': '50'}
CCAA_ALIAS = {'01': 'andaluc', '02': 'aragon', '03': 'asturias', '04': 'balears|baleares', '05': 'canarias', '06': 'cantabria',
              '07': 'castilla y leon', '08': 'castilla-la mancha|castilla la mancha', '09': 'cataluna|catalunya',
              '10': 'valenciana|valencia', '11': 'extremadura', '12': 'galicia', '13': 'madrid', '14': 'murcia',
              '15': 'navarra', '16': 'pais vasco|euskadi|vasco', '17': 'la rioja', '18': 'ceuta', '19': 'melilla'}


UNI_CIUDAD = {'internacional de andalucia': '41', 'coruna': '15', 'vigo': '36', 'santiago': '15', 'elche': '03', 'castellon': '12', 'jaume i': '12',
              'cartagena': '30', 'alcala': '28', 'rey juan carlos': '28', 'carlos iii': '28', 'complutense': '28',
              'autonoma de madrid': '28', 'politecnica de madrid': '28', 'pablo de olavide': '41', 'pompeu fabra': '08',
              'rovira i virgili': '43', 'lleida': '25', 'girona': '17', 'barcelona': '08', 'cataluna': '08', 'catalunya': '08',
              'pais vasco': '48', 'euskal herriko': '48', 'oviedo': '33', 'laguna': '38', 'las palmas': '35',
              'illes balears': '07', 'islas baleares': '07', 'extremadura': '06', 'castilla-la mancha': '13',
              'cantabria': '39', 'navarra': '31', 'rioja': '26', 'valencia': '46', 'cordoba': '14', 'cadiz': '11',
              'almeria': '04', 'huelva': '21', 'jaen': '23', 'granada': '18', 'malaga': '29', 'sevilla': '41', 'murcia': '30',
              'alicante': '03', 'zaragoza': '50', 'salamanca': '37', 'valladolid': '47', 'leon': '24', 'burgos': '09'}
NACIONALES = re.compile(r'educacion a distancia|menendez pelayo')


def territorio_deducido(r, prov_ccaa):
    """Comunidad y provincia para entidades sin territorio en el inventario (universidades e instituciones)."""
    n = sin_acentos(r['nombre'])
    if r['ambito'] == 'universidades' and NACIONALES.search(n):
        return '', ''
    if r['ambito'] == 'universidades' and 'universi' in n:
        for k, pv in UNI_CIUDAD.items():
            if re.search(r'\b' + k + r'\b', n):
                return prov_ccaa[pv], pv
    if r['ambito'] == 'universidades' and len(r['nif']) == 9 and r['nif'][0] in 'QPS' and r['nif'][1:3].isdigit():
        pv = NIF_EXTRA.get(r['nif'][1:3], r['nif'][1:3])
        if pv in prov_ccaa:
            return prov_ccaa[pv], pv
    if r['ambito'] in ('otras_instituciones', 'universidades', 'sin_determinar'):
        n = sin_acentos(r['nombre'])
        for c, al in CCAA_ALIAS.items():
            if re.search(r'\b(' + al + r')', n):
                return c, ''
    return '', ''


# ---------- alias: nombres comunes, siglas, denominaciones antiguas y órganos internos ----------
def alias_automaticos(fichas, idx):
    """Nombres alternativos de cada entidad: siglas entre paréntesis, variantes bilingües, etiqueta de Wikidata,
    título de Wikipedia y órganos internos de DIR3 (direcciones generales, etc.) que dependen de ella."""
    out = []  # [nombre, entidad, origen]
    vistos = set()

    def add(nombre, e, origen):
        nombre = re.sub(r'\s+', ' ', nombre).strip(' -/,.')
        if len(nombre) < 2:
            return
        k = (sin_acentos(nombre), e)
        if k in vistos or sin_acentos(nombre) == sin_acentos(fichas[e]['nombre']):
            return
        vistos.add(k)
        out.append([nombre, e, origen])

    for e, r in enumerate(fichas):
        n = r['nombre']
        for sig in re.findall(r'\(([^)]{2,40})\)', n):
            if not re.fullmatch(r'[\d\s]+', sig) and sig.lower() not in ('sa', 's.a.', 'sl'):
                add(sig, e, 'sigla')
                add(re.sub(r'\s*\([^)]*\)', '', n), e, 'sigla')
        if r['tipo'] != 'ayuntamiento' and '/' in n:
            partes = [x.strip() for x in re.sub(r'\s*\([^)]*\)', '', n).split('/')]
            if len(partes) == 2 and all(len(x.split()) >= 2 for x in partes):
                for parte in partes:
                    add(parte, e, 'bilingue')
        if r.get('resumen_fuente'):
            t = urllib.parse.unquote(r['resumen_fuente'].rsplit('/', 1)[-1]).replace('_', ' ')
            if r['tipo'] != 'ayuntamiento':
                add(re.sub(r'\s*\([^)]*\)$', '', t), e, 'wikipedia')
    # etiqueta de Wikidata (rama cache del repositorio, si está disponible)
    try:
        wd = json.loads(subprocess.run(['git', '-C', RAIZ, 'show', 'origin/cache:wikidata/wikidata.json'], capture_output=True, check=True).stdout)
        for x in wd.get('dir3', []):
            e = idx.get('es-dir3-' + x.get('clave', ''))
            if e is not None and x.get('label') and fichas[e]['tipo'] != 'ayuntamiento':
                add(x['label'], e, 'wikidata')
    except Exception as ex:
        print('sin etiquetas de Wikidata:', ex, file=sys.stderr)
    # órganos internos de DIR3 -> entidad empleadora más cercana hacia arriba
    with gzip.open(os.path.join(DATA, 'unidades.csv.gz'), 'rt', encoding='utf-8') as fh:
        U = {u['id']: u for u in csv.DictReader(fh)}
    veces = Counter(sin_acentos(u['nombre']) for u in U.values())
    for u in U.values():
        if u['ambito'] not in ('estatal', 'autonomico', 'otras_instituciones') or u['nivel'] == '1':
            continue
        nom = u['nombre']
        if veces[sin_acentos(nom)] > 2 or len(nom) < 15 or not re.match(r'(direcci|secretar|subsecretar|agencia|instituto|servicio|cuerpo|centro|escuela|academia|inspecci|intervenci|abogac|delegaci|jefatura|tribunal|consejo|comisi|oficina|gerencia|fondo|museo|biblioteca|archivo|parque|confederaci|guardia|policia|ertzain|mossos)', sin_acentos(nom)):
            continue
        x, pasos = u, 0
        while x and 'es-dir3-' + x['id'] not in idx and pasos < 12:
            x = U.get(x['sup']); pasos += 1
        if x and x['id'] != u['id'] and 'es-dir3-' + x['id'] in idx:
            add(nom, idx['es-dir3-' + x['id']], 'organo')
    return out


def alias_curados(fichas, idx, filas, pubs):
    nom = {sin_acentos(r['nombre']): i for i, r in enumerate(fichas)}
    out = []
    textos = None
    with open(os.path.join(RAIZ, 'referencia', 'alias.csv'), newline='', encoding='utf-8') as fh:
        for a in csv.DictReader(fh):
            d = a['destino'].strip()
            e = idx.get(d, nom.get(sin_acentos(d), -1)) if d else -1
            if d and e == -1:
                print('alias sin destino en el inventario:', a['alias'], d, file=sys.stderr)
            rows = []
            if a['patron']:
                if textos is None:
                    textos = [sin_acentos(' '.join((r['titulo'], r['plazas'], r['organo_texto'], r['departamento'], r['epigrafe']))) for r in pubs]
                rx = re.compile(a['patron'])
                rows = [j for j, t in enumerate(textos) if rx.search(t)]
            elif e >= 0:
                rows = [j for j, f in enumerate(filas) if f['ent'] == e]
            delta, prev = [], 0
            for j in rows:
                delta.append(j - prev); prev = j
            otros = [x.strip() for x in a['otros_nombres'].split('|') if x.strip()]
            out.append([a['alias'], otros, e, a['nota'], len(rows), delta])
    return out


def catalogo_alias(dpu, cat_idx):
    """Denominaciones frecuentes de cada puesto del catálogo (para buscar), normalizadas y sin repetir."""
    out = defaultdict(list)
    f = os.path.join(dpu, 'alias.csv')
    if not cat_idx or not os.path.exists(f):
        return []
    with open(f, newline='', encoding='utf-8') as fh:
        for a in csv.DictReader(fh):
            j = cat_idx.get(a['puesto_id'])
            d = sin_acentos(a['denominacion']).strip()
            if j and len(out[j]) < 40 and 3 <= len(d) <= 80 and d not in out[j]:
                out[j].append(d)
    return [' | '.join(out.get(j + 1, [])) for j in range(len(cat_idx))]


MESES_N = {m: i + 1 for i, m in enumerate(['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'])}
ACTOS_SEGUIMIENTO = {'admitidos', 'tribunal', 'resultado', 'nombramiento', 'correccion', 'otro', 'bolsa'}


def cronologia(filas, pubs, fichas):
    """cronologia.json: publicaciones de cada convocatoria de empleo, en orden.
    {"c": {fila_convocatoria: [[fila | -1, día, origen, etiqueta], ...]}}
    origen 0 = el BOE la enlaza como disposición posterior; 1 = misma entidad y mismo puesto, después de la convocatoria
    y antes de la siguiente (aproximación). etiqueta: lo que dice el BOE («SE APRUEBA la relación…»), solo en origen 0."""
    fila_id = {r['id']: j for j, r in enumerate(pubs)}
    out = defaultdict(list)
    vistos = defaultdict(set)
    # 1) BOE: <posteriores> de cada convocatoria (caché de la rama cache-docs)
    nb = 0
    for anio in range(2021, 2031):
        try:
            txt = subprocess.run(['git', '-C', RAIZ, 'show', f'origin/cache-docs:boe/{anio}.jsonl'], capture_output=True, check=True).stdout.decode('utf-8')
        except Exception:
            continue
        for linea in txt.splitlines():
            try:
                r = json.loads(linea)
            except ValueError:
                continue
            j = fila_id.get(r.get('id'))
            if j is None or not r.get('posteriores'):
                continue
            for ref, pal, texto in r['posteriores']:
                k = fila_id.get(ref, -1)
                if k >= 0:
                    dia = filas[k]['dia']
                else:  # sin la disposición: fecha de la resolución que cita el BOE
                    m = re.search(r'de (\d{1,2}) de (' + '|'.join(MESES_N) + r')(?: de (\d{4}))?', texto)
                    if not m:
                        continue
                    y = int(m.group(3)) if m.group(3) else int(ref.split('-')[2])
                    try:
                        dia = (datetime.date(y, MESES_N[m.group(2)], int(m.group(1))) - DIA0).days
                    except ValueError:
                        continue
                if dia < filas[j]['dia']:
                    continue
                out[j].append([k, dia, 0, (pal + ' ' + texto)[:160]])
                vistos[j].add(k)
                nb += 1
    # 2) entidades locales: misma entidad y misma denominación del puesto, actos de seguimiento hasta la siguiente
    #    convocatoria de ese puesto (máx. 18 meses). En comunidades y Estado hay demasiados procesos a la vez para esto.
    grupos = defaultdict(list)
    for j, f in enumerate(filas):
        if f['ent'] == 65535 or not f['puesto'] or fichas[f['ent']]['ambito'] != 'local':
            continue
        grupos[(f['ent'], f['puesto'])].append(j)
    nr = 0
    for js in grupos.values():
        convs = [j for j in js if filas[j]['_acto'] == 'convocatoria']
        if not convs:
            continue
        for a, j in enumerate(convs):
            fin = filas[convs[a + 1]]['dia'] - 1 if a + 1 < len(convs) else filas[j]['dia'] + 540
            fin = min(fin, filas[j]['dia'] + 540)
            for k in js:
                f = filas[k]
                if k != j and filas[j]['dia'] <= f['dia'] <= fin and f['_acto'] in ACTOS_SEGUIMIENTO and k not in vistos[j] and not f['dup']:
                    vistos[j].add(k)
                    out[j].append([k, f['dia'], 1, ''])
                    nr += 1
    for j in out:
        out[j].sort(key=lambda x: x[1])
    with open(os.path.join(OUT, 'cronologia.json'), 'w', encoding='utf-8') as fh:
        fh.write('{"c":{\n' + ',\n'.join(f'"{j}":' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for j, v in sorted(out.items())) + '}}\n')
    print(f'cronología: {len(out)} convocatorias con publicaciones posteriores ({nb} enlazadas por el BOE, {nr} por entidad y puesto)', file=sys.stderr)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'textos'))
    fichas = leer('fichas.csv')
    terr = leer('territorio.csv')
    mun = {t['codigo_ine']: t['nombre'] for t in terr if t['nivel'] == 'municipio'}
    prov_ccaa = {t['codigo_ine']: t['padre_uid'][-2:] for t in terr if t['nivel'] == 'provincia'}
    deducidas = 0
    for r in fichas:
        if not r['ccaa']:
            c, pv = territorio_deducido(r, prov_ccaa)
            if c:
                r['ccaa'], r['provincia'] = c, r['provincia'] or pv
                deducidas += 1
    print('territorio deducido (NIF o nombre):', deducidas, file=sys.stderr)
    uids = [r['uid'] for r in fichas]
    idx = {u: i for i, u in enumerate(uids)}

    # --- publicaciones de todas las fuentes
    pubs = []
    for f in sorted(glob.glob(os.path.join(DATA, 'publicaciones', '*.csv'))):
        with open(f, newline='', encoding='utf-8') as fh:
            pubs += list(csv.DictReader(fh))
    pubs = [r for r in pubs if r['fecha'] >= '2021-01-01']
    # La Universitat Internacional de Catalunya (UIC) es privada: CIDO la publica y el emparejado la confundía con la UIMP
    privadas = re.compile(r'Universitat Internacional de Catalunya')
    n0 = len(pubs)
    pubs = [r for r in pubs if not (r['boletin'] == 'cido' and privadas.search(r['organo_texto'] + ' ' + r['departamento'] + ' ' + r['titulo']))]
    print('publicaciones de entidades privadas descartadas:', n0 - len(pubs), file=sys.stderr)
    pubs.sort(key=lambda r: (r['fecha'], r['boletin'], r['id']))
    print('publicaciones leídas', len(pubs), file=sys.stderr)

    dic = defaultdict(dict)

    def cod(campo, valor):
        d = dic[campo]
        if valor not in d:
            d[valor] = len(d)
        return d[valor]

    for c in ('tipo_acto', 'proceso', 'familia', 'emparejado', 'sistema', 'turno', 'personal', 'grupos', 'boletin', 'duracion'):
        cod(c, '')

    # catálogo de puestos (data/puestos/, opcional): puesto principal de cada publicación
    cat, cat_idx, asig = [], {}, {}
    dpu = os.path.join(DATA, 'puestos')
    if os.path.exists(os.path.join(dpu, 'catalogo.csv')):
        with open(os.path.join(dpu, 'catalogo.csv'), newline='', encoding='utf-8') as fh:
            cat = list(csv.DictReader(fh))
        cat_idx = {c['id']: j + 1 for j, c in enumerate(cat)}
        with gzip.open(os.path.join(dpu, 'asignaciones.csv.gz'), 'rt', encoding='utf-8', newline='') as fh:
            for a in csv.DictReader(fh):
                o = int(a['orden'] or 9)
                if a['puesto_id'] in cat_idx and (a['id'] not in asig or o < asig[a['id']][0]):
                    asig[a['id']] = (o, cat_idx[a['puesto_id']])
        print('catálogo de puestos:', len(cat), 'puestos,', len(asig), 'publicaciones asignadas', file=sys.stderr)
    assert len(cat) < 255
    filas = []
    for r in pubs:
        b = r['boletin']
        sistema, turno, personal, grupos, proceso = r['sistema'], r['turno'], r['personal'], r['grupos'], r['proceso']
        txt = ' '.join((r['plazas'], r['titulo'], r['epigrafe']))
        tn = sin_acentos(txt)
        dur = ''
        if b == 'cido':
            sistema = CIDO_SISTEMA.get(sistema, '')
            personal, dur = CIDO_PERSONAL.get(personal, ('', ''))
            grupos = grupo_cido(grupos)
            proceso = 'provision_puestos' if sistema == 'libre_designacion' else ('docente_universitario' if proceso == 'docente_universitario' else 'ingreso')
        if not dur:
            dur = 'temporal' if TEMPORAL.search(tn) else 'fijo' if FIJO.search(tn) else ''
        if b == 'boe':
            estab = 1 if r['estabilizacion'] == 'si' else 0
        else:
            estab = 1 if re.search(r'estabiliz|estabilitz', tn) else 0
        ci = asig.get(r['id'], (0, 0))[1]
        dia = (datetime.date.fromisoformat(r['fecha']) - DIA0).days
        pl = calc_plazo(r['fecha'], r['plazo']) if r['plazo'] else None
        pini = pfin = 0
        if pl:
            pini = min(255, (datetime.date.fromisoformat(pl[0]) - DIA0).days - dia)
            pfin = (datetime.date.fromisoformat(pl[1]) - DIA0).days
        fam = cat[ci - 1]['familia'] if ci else 'docencia_universitaria' if proceso == 'docente_universitario' else familia(txt)
        pu = puesto(r['plazas'], r['titulo'])
        try:
            np_ = min(int(r['n_plazas']), 65534) if r['n_plazas'] else 65535
        except ValueError:
            np_ = 65535
        filas.append({
            'dia': dia, 'pini': pini, 'pfin': pfin, 'anex': 1 if ANUNCIA_EXAMEN.search(sin_acentos(r['titulo'])) else 0,
            'ent': idx.get(r['entidad_uid'], 65535),
            'acto': cod('tipo_acto', r['tipo_acto']), 'proceso': cod('proceso', proceso), 'plazas': np_,
            'sistema': cod('sistema', sistema), 'turno': cod('turno', turno), 'personal': cod('personal', personal),
            'grupos': cod('grupos', grupos), 'estab': estab, 'familia': cod('familia', fam),
            'boletin': cod('boletin', b), 'catpuesto': ci, 'duracion': cod('duracion', dur), 'dup': 0,
            '_puesto': pu, '_bol': b, '_cit': r['boletines_citados'], '_acto': r['tipo_acto'], '_eid': r['entidad_uid'],
            'texto': (r['plazas'] or r['titulo'])[:130],
            'url': re.sub(r'^https?://(www\.(?!boa\.))?', '', r['url_html'] or r['url_pdf']),
        })

    # --- duplicados: extracto del BOE de una convocatoria que ya tenemos en el boletín que cita
    alias_cido = {'dogc', 'bop-08', 'bop-17', 'bop-25', 'bop-43', 'cido'}
    fuentes = {f['_bol'] for f in filas}
    conv_por = defaultdict(list)  # (boletin, entidad) -> días de convocatorias
    for f in filas:
        if f['_bol'] != 'boe' and f['_acto'] == 'convocatoria' and f['_eid']:
            conv_por[(f['_bol'], f['_eid'])].append(f['dia'])
    ndup = 0
    for f in filas:
        if f['_bol'] != 'boe' or f['_acto'] != 'convocatoria' or not f['_eid'] or not f['_cit']:
            continue
        for c in f['_cit'].split('|'):
            bol = c.split(':')[0]
            bol = 'cido' if bol in alias_cido else bol
            if bol not in fuentes:
                continue
            if any(-30 <= f['dia'] - d <= 540 for d in conv_por.get((bol, f['_eid']), ())):
                f['dup'] = 1
                ndup += 1
                break
    print('extractos del BOE marcados como duplicados:', ndup, file=sys.stderr)
    # CIDO también recoge, traducidas al catalán, convocatorias del Estado y de otras comunidades que se publican en el BOE.
    # El original es el del BOE (en castellano): la copia de CIDO se marca como repetida si cita un BOE que tenemos.
    ficha_uid = {r['uid']: r for r in fichas}
    dias_boe = {f['dia'] for f in filas if f['_bol'] == 'boe'}
    # Si la entidad es catalana, la copia solo sobra cuando el BOE trae ese día una convocatoria de la misma entidad: se queda
    # la del BOE, en castellano. Las que solo están en catalán se conservan.
    boe_por = defaultdict(list)  # (entidad, día) -> convocatorias del BOE
    for f in filas:
        if f['_bol'] == 'boe' and f['_acto'] == 'convocatoria' and f['_eid']:
            boe_por[(f['_eid'], f['dia'])].append(f)
    del_estado = re.compile(r'Banco de España|Tribunal (de Cuentas|Constitucional|Supremo)|Cortes Generales|Congreso de los Diputados|Senado|'
                            r'Consejo (General del Poder Judicial|de Estado|de Seguridad Nuclear)|Defensor del Pueblo')
    ncido = 0
    for f in filas:
        if f['_bol'] != 'cido' or f['dup'] or not f['_cit']:
            continue
        fi = ficha_uid.get(f['_eid'])
        if not fi:
            continue
        de_fuera = fi['ambito'] == 'estatal' or fi['ccaa'] not in ('', '09') or del_estado.search(fi['nombre'])
        for c in f['_cit'].split('|'):
            x = c.split(':')
            if x[0] == 'boe' and len(x) > 2 and x[2][:4].isdigit():
                try:
                    d = (datetime.date.fromisoformat(x[2]) - DIA0).days
                except ValueError:
                    continue
                mismas = boe_por.get((f['_eid'], d), ()) if f['_acto'] == 'convocatoria' else ()
                if fi['ambito'] not in ('local', 'universidades'):  # la Generalitat publica muchas a la vez: mismas plazas y fechas cercanas
                    mismas = [g for g in mismas if g['plazas'] == f['plazas'] != 65535 and 0 <= d - f['dia'] <= 120]
                if mismas or (de_fuera and d in dias_boe):
                    f['dup'] = 1
                    ncido += 1
                    for g in mismas:
                        g['dup'] = 0
                    break
    print('copias de CIDO (en catalán) de convocatorias del BOE marcadas como repetidas:', ncido, file=sys.stderr)

    # --- diccionario de puestos (por frecuencia; 0 = sin puesto)
    cp = Counter(f['_puesto'] for f in filas if f['_puesto'])
    puestos = [''] + [p for p, n in cp.most_common(65534) if n >= 2]
    ipu = {p: i for i, p in enumerate(puestos)}

    # --- pub.bin en columnas
    COLS = [('dia', 'H'), ('ent', 'H'), ('plazas', 'H'), ('puesto', 'H'), ('sistema', 'B'), ('turno', 'B'), ('personal', 'B'),
            ('grupos', 'B'), ('acto', 'B'), ('proceso', 'B'), ('familia', 'B'), ('boletin', 'B'), ('duracion', 'B'),
            ('estab', 'B'), ('dup', 'B'), ('catpuesto', 'B'), ('pfin', 'H'), ('pini', 'B'), ('anex', 'B')]
    for f in filas:
        f['puesto'] = ipu.get(f['_puesto'], 0)
    cronologia(filas, pubs, fichas)
    for k in ('sistema', 'turno', 'personal', 'grupos'):
        assert len(dic[k]) < 256, k
    desc, off = [], 0
    import io
    with io.BytesIO() as fh:
        for k, t in COLS:
            a = array.array(t, (f[k] for f in filas))
            if sys.byteorder != 'little':
                a.byteswap()
            b = a.tobytes()
            if off % 2:
                fh.write(b'\0'); off += 1
            desc.append([k, 'u16' if t == 'H' else 'u8', off])
            fh.write(b)
            off += len(b)
        crudo = fh.getvalue()
    # en base64 (texto) para que cualquier alojamiento lo sirva, incluidos los que no aceptan binarios
    with open(os.path.join(OUT, 'pub.b64.txt'), 'wb') as fh:
        fh.write(base64.b64encode(crudo))

    for j in range(0, len(filas), TROZO):
        with open(os.path.join(OUT, 'textos', f'{j // TROZO:03d}.json'), 'w', encoding='utf-8') as fh:
            fh.write('[\n' + ',\n'.join(json.dumps([f['texto'], f['url']], ensure_ascii=False, separators=(',', ':')) for f in filas[j:j + TROZO]) + '\n]\n')

    # --- fechas de examen (BOE): [fila, día del examen, hora, ejercicio, contexto, id del anuncio, fila del anuncio]
    fila_id = {r['id']: j for j, r in enumerate(pubs)}
    examenes = []
    fex = os.path.join(DATA, 'fechas', 'examenes.csv')
    if os.path.exists(fex):
        for x in leer(os.path.join('fechas', 'examenes.csv')):
            j = fila_id.get(x['convocatoria'], fila_id.get(x['anuncio'], -1))
            if j < 0:
                continue
            examenes.append([j, (datetime.date.fromisoformat(x['fecha_examen']) - DIA0).days, x['hora'], x['ejercicio'],
                             x['contexto'][:240], x['anuncio'], fila_id.get(x['anuncio'], -1)])
    with open(os.path.join(OUT, 'examenes.json'), 'w', encoding='utf-8') as fh:
        fh.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in examenes) + '\n]\n')
    print('fechas de examen:', len(examenes), '· plazos calculados:', sum(1 for f in filas if f['pfin']),
          '· anuncios de examen por título:', sum(f['anex'] for f in filas), file=sys.stderr)

    # --- entidades
    n_pub_ent = Counter(f['ent'] for f in filas if f['ent'] != 65535)
    canales = defaultdict(list)
    with open(os.path.join(DATA, 'canales.csv'), newline='', encoding='utf-8') as fh:
        for c in csv.DictReader(fh):
            canales[c['uid']].append([c['canal'], c['base'], int(c['n_observadas'] or 0), c['url'] if c['canal'] == 'web' else ''])
    lineas_e, detalle = [], []
    for i, r in enumerate(fichas):
        lineas_e.append([r['uid'], r['nombre'], cod('tipo', r['tipo']), cod('ambito', r['ambito']), r['ccaa'], r['provincia'],
                         r['municipio_ine'], idx.get(r['padre_uid'], -1), r['web'], r['logo_url'], n_pub_ent.get(i, 0), r['nif']])
        detalle.append([r['funciones'], r['descripcion_wikidata'], r['resumen'][:600], r['resumen_fuente'], r['wikidata'],
                        r['logo_licencia'], r['logo_autor'], r['logo_pagina'], canales.get(r['uid'], [])])

    def volcar(nombre, xs):
        with open(os.path.join(OUT, nombre), 'w', encoding='utf-8') as fh:
            fh.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in xs) + '\n]\n')

    volcar('entidades.json', lineas_e)
    auto = alias_automaticos(fichas, idx)
    cur = alias_curados(fichas, idx, filas, pubs)
    with open(os.path.join(OUT, 'alias.json'), 'w', encoding='utf-8') as fh:
        json.dump({'curados': cur, 'nombres': auto}, fh, ensure_ascii=False, separators=(',', ':'))
    print('alias curados', len(cur), 'automáticos', len(auto), Counter(a[2] for a in auto), file=sys.stderr)
    volcar('fichas.json', detalle)

    boletines = {b['id']: [b['siglas'] or b['nombre'], b['nombre'], b['url'], b['nivel'], b['ccaa']] for b in leer('boletines.csv')}
    boletines.setdefault('cido', ['CIDO', 'CIDO (Diputació de Barcelona): DOGC y BOP de Cataluña', 'https://cido.diba.cat', 'autonomico', '09'])
    boletines.setdefault('web', ['Webs', 'Webs de empleo de las propias entidades', '', 'web', ''])
    por_fuente = defaultdict(lambda: [0, 0, 0, 0, '9999', '0000'])
    for f, r in zip(filas, pubs):
        x = por_fuente[f['_bol']]
        x[0] += 1; x[1] += f['ent'] != 65535; x[2] += f['plazas'] != 65535; x[3] += f['dup']
        x[4] = min(x[4], r['fecha']); x[5] = max(x[5], r['fecha'])
    meta = {
        'generado': open(os.path.join(DATA, '_fecha_descarga.txt')).read().strip(),
        'ultima_publicacion': max(r['fecha'] for r in pubs if r['boletin'] != 'web'),
        'dia0': DIA0.isoformat(), 'n': len(filas), 'n_examenes': len(examenes), 'trozo': TROZO, 'bin': desc,
        'campos_entidad': ['uid', 'nombre', 'tipo', 'ambito', 'ccaa', 'provincia', 'municipio_ine', 'padre', 'web', 'logo', 'n_pub', 'nif'],
        'campos_ficha': ['funciones', 'descripcion_wikidata', 'resumen', 'resumen_fuente', 'wikidata', 'logo_licencia', 'logo_autor', 'logo_pagina', 'canales'],
        'dic': {k: [v for v, _ in sorted(d.items(), key=lambda x: x[1])] for k, d in dic.items()},
        'puestos': puestos,
        'catalogo': [[c['id'], c['nombre'], cat_idx.get(c['padre'], 0), c['familia'], c['grupo'], c['titulacion'], c['personal'],
                      c['ambito'], c['cno_denominacion'], c['fuente']] for c in cat],
        'catalogo_alias': catalogo_alias(dpu, cat_idx),
        'ccaa': {t['codigo_ine']: t['nombre'] for t in terr if t['nivel'] == 'ccaa'},
        'provincias': {t['codigo_ine']: [t['nombre'], t['padre_uid'][-2:]] for t in terr if t['nivel'] == 'provincia'},
        'municipios': mun,
        'boletines': boletines,
        'fuentes': {k: v for k, v in por_fuente.items()},
        'cobertura': leer('cobertura.csv'),
    }
    with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, separators=(',', ':'))
    fams = Counter(meta['dic']['familia'][f['familia']] for f in filas)
    print('filas', len(filas), 'puestos', len(puestos), 'familias', fams.most_common(), file=sys.stderr)


if __name__ == '__main__':
    main()
