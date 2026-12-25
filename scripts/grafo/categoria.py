"""Categoría laboral de cada temario: grupo/subgrupo (A1, A2, B, C1, C2, AP) y tipo de personal.

Uso: python3 scripts/grafo/categoria.py <temarios.json de la web> [--puestos asignaciones.csv.gz]

Fuentes, por orden: el nombre del puesto del temario; el texto de la convocatoria en el BOE
(.cache-local/boe_xml, si está); la clasificación de la publicación (data/publicaciones);
el catálogo de puestos (data/puestos/catalogo.csv) a través de las asignaciones.
Escribe data/grafo/temario_categoria.csv (temario, grupos, personal, fuente_grupo, fuente_personal).
"""
import argparse
import csv
import glob
import gzip
import html
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
csv.field_size_limit(10 ** 9)
ORDEN = ['A1', 'A2', 'B', 'C1', 'C2', 'AP']


def norm(s):
    s = unicodedata.normalize('NFD', (s or '').lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


# «subgrupo A1», «grupo C, subgrupo C2», «grupo A2», «subgrup C1», «agrupaciones profesionales»
G_SUB = re.compile(r'\bsub-?grup(?:o|s)?\s*:?\s*(a1|a2|c1|c2)\b')
G_GRU = re.compile(r'\bgrup(?:o|s)?\s*(?:de\s+(?:clasificacion|titulacion)\s*)?:?\s*(a1|a2|c1|c2|b)\b(?!\s*[/-]?\s*\d)')
G_AP = re.compile(r'agrupaci(?:on|ons|ones)\s+profesional|\bgrupo\s+e\b|\bgrup\s+e\b|\bgrupo\s+ap\b|\bgrup\s+ap\b')


# en promoción interna las bases citan también el grupo de origen: «funcionario de carrera del subgrupo C1»
ORIGEN = re.compile(r'(cuerpos? (?:o|y|u) escalas?|cossos? (?:o|i) escales?|servicio activo|prestados|de carrera|pertenec|procedentes?|desde|antiguedad|valorara|desempenad)[^.;]{0,90}$')


def _busca(rx, t):
    return Counter(m.group(1).upper() for m in rx.finditer(t) if not ORIGEN.search(t[max(0, m.start() - 110):m.start()]))


def grupos_texto(t):
    t = norm(t)
    g = _busca(G_SUB, t)
    if not g:
        g = _busca(G_GRU, t)
    n_ap = len(G_AP.findall(t))
    if n_ap:
        g['AP'] += n_ap
    return g


# grupo por la denominación del puesto (TREBEP art. 76 y nombres habituales de cuerpos y escalas); el primero que casa
POR_NOMBRE = [
    ('A2', r'\bgestion procesal'),
    ('C1', r'\btramitacion procesal'),
    ('C2', r'\bauxiliar(es)? administrativ|\bauxili(o|ar) judicial|\bauxiliar(es)? (de enfermeria|de clinica|de biblioteca|de archivo)|\btecnic(o|a)s? (en )?cuidados auxiliares|\bcuerpo general auxiliar|\bauxiliars? administratiu'),
    ('AP', r'\bsubalterno|\bordenanza|\bconserje|\bpeon(es)?\b|\boperari(o|a|s)|\blimpiador|\bceladore?s?\b|\bmozo|\bagrupaciones profesionales|\bnetejador|\bconserge|\bmosso\b'),
    ('A2', r'\bingenier(o|a|os) tecnic|\barquitect(o|a|os) tecnic|\bcuerpo tecnico de (auditoria|hacienda)|\bcuerpo de gestion|\bescala de gestion|\bcuerpo tecnico de gestion|\bgestion procesal|\btecnic(o|a)s? de gestion|\btecnic(o|a)s? medi|\bdiplomad|\benfermer|\btrabajador(a|es)? social|\bfisioterapeut|\bmaestr(o|a|os)\b|\bsubinspector|\bingenieros? tecnicos|\bgestio\b|\btecnic(a|s)? mitj'),
    ('A1', r'\bcuerpo superior|\bescala superior|\bcuerpos? (de )?(letrados|abogados del estado|diplomatic|notarios|registradores)|\bfacultativ(o|a|os) superior|\btecnic(o|a)s? superior|\btitulad(o|a)s? superior|\binspector(es)? de hacienda|\binspector(es)? de trabajo|\bcientific(o|a)s? superior|\bmedic(o|a)s?\b|\bfarmaceutic|\bveterinari|\bletrad|\bingenier(o|a|os) (de caminos|industrial|agronom|de montes|navales|aeronautic|de minas)|\bcuerpo de ingenieros (de caminos|navales|aeronauticos|agronomos|de montes|de minas|industriales)|\barquitect(o|a|os)\b(?! tecnic)|\bescala tecnica superior|\bcos superior|\btecnic(a|s)? superior'),
    ('C1', r'\badministrativ(o|a|os)\b|\bcuerpo ejecutivo|\bescala ejecutiva|\bescala basica de policia|\bpolicia (local|nacional|municipal|foral)|\bagente(s)? de (la )?policia|\btramitacion procesal|\btecnic(o|a)s? especialista|\btecnic(o|a)s? superior(es)? en|\bayudantes? de instituciones penitenciarias|\bbomber|\bagents? de la policia|\bagent de policia|\badministratiu'),
]
POR_NOMBRE = [(g, re.compile(rx)) for g, rx in POR_NOMBRE]


def grupo_nombre(t):
    t = norm(t)
    if re.match(r'cuerpos\b', t):
        # convocatoria conjunta de varios cuerpos: todos sus grupos
        return {g for g, rx in POR_NOMBRE if rx.search(t)}
    for g, rx in POR_NOMBRE:
        if rx.search(t):
            return {g}
    return set()


def grupos_pub(s):
    """Normaliza la columna grupos de las publicaciones («A|A1», «C1 - Batxillerat…», «Agrupacions professionals»)."""
    out = set()
    for p in (s or '').split('|'):
        p = norm(p).strip()
        m = re.match(r'^(a1|a2|c1|c2|b)\b', p)
        if m:
            out.add(m.group(1).upper())
        elif p.startswith('agrupaci') or p in ('e', 'ap'):
            out.add('AP')
    return out


def personal_texto(t):
    t = norm(t)
    out = set()
    if re.search(r'\bpersonal\s+laboral|\blaboral\b|\bcontratad', t):
        out.add('laboral')
    if re.search(r'\bfuncionari|\bcuerpo\b|\bcos\b|\bescala\b|\binterin', t):
        out.add('funcionario')
    if re.search(r'\bestatutari', t):
        out.add('estatutario')
    return out


def texto_boe(id_):
    f = RAIZ / '.cache-local' / 'boe_xml' / (id_ + '.xml')
    if not f.exists():
        return ''
    x = f.read_text(encoding='utf-8', errors='replace')
    m = re.search(r'<texto>(.*)</texto>', x, re.S)
    return html.unescape(re.sub(r'<[^>]+>', ' ', m.group(1) if m else x))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('temarios')
    ap.add_argument('--puestos', default=str(RAIZ / 'data' / 'puestos' / 'asignaciones.csv.gz'))
    a = ap.parse_args()
    T = json.load(open(a.temarios, encoding='utf-8'))['t']
    ids = {t[0].split('#')[0] for t in T}
    urls = {t[10] for t in T}
    pub, pub_url = {}, {}
    for f in glob.glob(str(RAIZ / 'data' / 'publicaciones' / '*.csv')):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            v = (r['personal'], r['grupos'], r['titulo'])
            if r['id'] in ids:
                pub[r['id']] = v
            if r['url_html'] in urls:
                pub_url[r['url_html']] = v
    cat = {}
    p_cat = RAIZ / 'data' / 'puestos' / 'catalogo.csv'
    if p_cat.exists():
        # solo puestos concretos: los genéricos (técnico superior, PAS, personal laboral…) abarcan varios grupos
        # y solo si sus patrones casan con el nombre del puesto del temario (hay asignaciones erróneas)
        for r in csv.DictReader(open(p_cat, encoding='utf-8')):
            if 'genérico' in r['nombre'].lower() or r['id'] in ('pas-universidad', 'personal-laboral', 'laboral', 'funcionario'):
                continue
            pats = []
            for x in (r['patrones'] or '').split(' ; '):
                try:
                    pats.append(re.compile(x.strip()))
                except re.error:
                    pass
            cat[r['id']] = (r['grupo'], r['personal'], pats)
    asig = {}
    if Path(a.puestos).exists():
        with gzip.open(a.puestos, 'rt', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['id'] in ids:
                    asig.setdefault(r['id'], {})[int(r['orden'] or 1)] = r['puesto_id']
    filas, cuenta = [], Counter()
    for t in T:
        conv, _, plaza = t[0].partition('#')
        nombre = f'{t[4]} {t[5]}'
        p = pub.get(conv) or pub_url.get(t[10]) or ('', '', '')
        g, fg = set(grupos_texto(nombre)), 'puesto'
        if not g:
            g, fg = grupo_nombre(t[4]), 'nombre'
        if not g:
            c = grupos_texto(p[2])
            g, fg = set(c), 'titulo'
        pa = asig.get(conv, {})
        pid = pa.get(int(plaza)) if plaza.isdigit() else None
        pid = pid or (pa.get(1) if len(set(pa.values())) == 1 else None)
        ok_cat = bool(pid and pid in cat and any(x.search(norm(nombre)) for x in cat[pid][2]))
        if not g and ok_cat and cat[pid][0] in ORDEN:
            g, fg = {cat[pid][0]}, 'catalogo'
        if not g and conv.startswith('BOE-'):
            c = grupos_texto(texto_boe(conv))
            # una convocatoria con varias plazas cita varios grupos: nos quedamos con los que más salen
            if c:
                top = c.most_common(1)[0][1]
                g, fg = {k for k, v in c.items() if v >= max(1, top / 3)}, 'bases'
        if not g and not conv.startswith('BOE-'):
            # en el BOE esta columna sale del mismo texto y recoge también los grupos de origen
            g, fg = grupos_pub(p[1]), 'publicacion'
        if not g:
            fg = ''
        per, fp = personal_texto(nombre), 'puesto'
        if not per:
            per, fp = personal_texto(p[2]), 'titulo'
        if not per and p[0] and '|' not in p[0]:
            per, fp = personal_texto(p[0]) or ({p[0]} if p[0] in ('funcionario', 'laboral', 'estatutario') else set()), 'publicacion'
        if not per and ok_cat and cat[pid][1] in ('funcionario', 'laboral', 'estatutario'):
            per, fp = {cat[pid][1]}, 'catalogo'
        if not per:
            fp = ''
        gs = '|'.join(x for x in ORDEN if x in g)
        filas.append([t[0], gs, '|'.join(sorted(per)), fg, fp])
        cuenta['con_grupo' if gs else 'sin_grupo'] += 1
        cuenta['con_personal' if per else 'sin_personal'] += 1
        cuenta['g:' + (fg or '-')] += 1
    out = RAIZ / 'data' / 'grafo' / 'temario_categoria.csv'
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['temario', 'grupos', 'personal', 'fuente_grupo', 'fuente_personal'])
        w.writerows(filas)
    print(len(filas), dict(cuenta))


if __name__ == '__main__':
    main()
