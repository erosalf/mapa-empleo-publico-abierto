#!/usr/bin/env python3
"""Catálogo de puestos de trabajo y enlace de cada publicación con su puesto.

Lee scripts/puestos_catalogo.py y data/publicaciones/*.csv y escribe en data/puestos/:
  catalogo.csv      el catálogo (una fila por puesto, cuerpo, escala o categoría) con sus cifras 2021-hoy
  asignaciones.csv.gz  publicación -> puesto(s): id, orden, puesto_id, denominacion (texto tal como aparece), plazas, origen
  alias.csv         denominaciones reales encontradas para cada puesto, con su frecuencia (variantes y alias)
  sin_asignar.csv   denominaciones frecuentes que aún no encajan en el catálogo (para ampliarlo)
  resumen.json      cobertura

Uso: python3 scripts/puestos.py
"""
import collections
import csv
import glob
import gzip
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(__file__))
from puestos_catalogo import CATALOGO  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), '..')
DATA = os.path.join(RAIZ, 'data')
SALIDA = os.path.join(DATA, 'puestos')


def normalizar(t):
    t = (t or '').replace('l·l', 'll').replace('L·L', 'll').replace('’', "'").replace('`', "'")
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')
    t = re.sub(r'/(as|os|a|o|es|ra|ora|va|na)\b', '', t)
    t = re.sub(r'\b(boletin|butlleti|diario|diari|bulletin|boletim) oficial\b[^,;)]*', ' ', t)
    t = re.sub(r'\((a|as|os|es)\)', '', t)
    t = re.sub(r'\b(o|u|i|y) (la |el )?(oficiala|administrativa|tecnica|auxiliar administrativa|educadora|trabajadora|treballadora|psicologa|inspectora|agenta|policia)\b', '', t)
    return re.sub(r'\s+', ' ', t).strip()


# Parte del título que nombra lo convocado (tras "por la que se convoca...", "referente a...", etc.)
CORTE_TIT = re.compile(r'\b(por la que|por el que|per la qual|per la que|pola que|polo que|referente a|relativa a|relativo a|sobre la convocatoria|de convocatoria)\b')
PLAZA_TIT = re.compile(r'(?:\bplazas? de|\bpla[çc](?:a|es) d[e\']|\bprazas? de|\bllocs? de treball de|\bborsa de treball (?:de places )?d[e\']|\bbolsa de (?:trabajo|empleo) de)\s*(.{3,140})', re.I)
# Texto de entidad que no es puesto (evita falsos positivos: "Ayuntamiento de Policía...", "Servicio Andaluz de Salud")
QUITAR = re.compile(r'\b(ayuntamiento|ajuntament|concello|udala|diputacion|diputacio|universidad|universitat|consorcio|consorci|mancomunidad|mancomunitat|comarca|consell comarcal|cabildo|consell insular|institut municipal|patronato|organismo autonomo)\b de [a-z\'\- ]{2,40}')
# Órganos convocantes que por sí solos indican el cuerpo
ORGANOS_CUERPO = [('direccion general de la policia', 'policia nacional'), ('direccion general de la guardia civil', 'guardia civil'),
                  ('instituciones penitenciarias', 'instituciones penitenciarias'), ('servei catala de transit', ''), ('mossos', 'mossos d\'esquadra')]
ORGANOS_CUERPO = [x for x in ORGANOS_CUERPO if x[1]]
# Órganos convocantes citados en el título ("de la Dirección General de Recursos Humanos...") salvo los que identifican el cuerpo
ORGANO = re.compile(r'\b(de la |del |de l.)?(direccion general|direccio general|secretaria general|subsecretaria|viceconsejeria|conselleria|consejeria|departament|departamento|gerencia|agencia|ministerio|presidencia|rectorado|servicio|servei|instituto|institut)\b(?! de la (policia|guardia civil))[^,.;]{0,80}')


def compilar():
    ents = []
    for e in CATALOGO:
        rx = re.compile('|'.join('(?:%s)' % p for p in e['patrones']))
        ents.append((e['id'], e['prioridad'], rx))
    return ents


def buscar(texto, ents, maximo):
    """Devuelve [(puesto_id, inicio, fin)] sin solapes; gana prioridad mayor y luego coincidencia más larga."""
    cand = []
    for pid, prio, rx in ents:
        for m in rx.finditer(texto):
            if m.end() > m.start():
                cand.append((prio, m.end() - m.start(), -m.start(), pid, m.start(), m.end()))
    cand.sort(reverse=True)
    elegidos, ocupado, vistos = [], [], set()
    for prio, _, _, pid, a, b in cand:
        if pid in vistos or any(a < y and x < b for x, y in ocupado):
            continue
        elegidos.append((prio, pid, a, b))
        ocupado.append((a, b))
        vistos.add(pid)
    if any(p > 0 for p, *_ in elegidos):
        elegidos = [x for x in elegidos if x[0] > 0]
    elegidos.sort(key=lambda x: x[2])  # orden de aparición
    return [(pid, a, b) for _, pid, a, b in elegidos[:maximo]]


EPIGRAFE_GENERICO = re.compile(r'^(personal funcionario|personal laboral|personal de administracion|personal tecnico|procedimientos|funcionarios de la administracion del estado|funcionarios de las administraciones|funcionarios de los subgrupos|especialidades sanitarias)')


def items_de(r):
    """Denominaciones a analizar: el epígrafe del BOE si nombra un cuerpo, más los puestos del campo plazas o la parte útil del título."""
    ep = normalizar(r.get('epigrafe', '')) if r.get('boletin') == 'boe' else ''
    extra = [('', ep, 'epigrafe')] if ep and not EPIGRAFE_GENERICO.match(ep) else []
    items, maximo = _items_de(r)
    return extra + items, maximo


def _items_de(r):
    if r['plazas']:
        out = []
        for it in r['plazas'].split(' | '):
            m = re.match(r'\s*(\d+)\s+(.*)', it)
            out.append((int(m.group(1)) if m else '', (m.group(2) if m else it).strip(), 'plazas'))
        return out, 1
    tit = r['titulo'] or ''
    m = PLAZA_TIT.search(tit)
    if m:
        n = re.match(r'\s*(\d+)\s', tit)
        return [(int(n.group(1)) if n else '', m.group(1).strip(), 'titulo')], 3
    t = normalizar(tit)
    c = CORTE_TIT.search(t)
    if c:
        t = t[c.end():]
    t = ORGANO.sub(' ', t)
    completo = normalizar(tit)
    for org, cuerpo in ORGANOS_CUERPO:
        if org in completo and cuerpo not in t:
            t += ' ' + cuerpo
    return [('', t, 'titulo')], 4


def denominacion_corta(txt):
    t = normalizar(txt)
    t = re.split(r'\s*(,|;| per a | para | mediante | a cubrir | per cobrir| pel sistema| por el sistema| en turno| torn | \(| - | grupo | subgrupo | de la plantilla| vacant| incluid)', t)[0]
    return t.strip(' .:;"\'«»')[:80]


def es_convocatoria(r):
    return r['tipo_acto'] == 'convocatoria' and r['proceso'] != 'provision_puestos'


def main():
    ents = compilar()
    ids = [e['id'] for e in CATALOGO]
    assert len(ids) == len(set(ids)), 'ids repetidos en el catálogo'
    por_id = {e['id']: e for e in CATALOGO}
    for e in CATALOGO:
        assert not e['padre'] or e['padre'] in por_id, (e['id'], e['padre'])

    os.makedirs(SALIDA, exist_ok=True)
    stats = collections.defaultdict(lambda: {'conv': 0, 'plazas': 0, 'ent': set(), 'pubs': 0, 'anios': collections.Counter()})
    alias = collections.defaultdict(collections.Counter)
    sin = collections.Counter()
    total = conv = conv_ok = pubs_ok = 0
    por_bol = collections.defaultdict(lambda: [0, 0])

    fa = gzip.open(os.path.join(SALIDA, 'asignaciones.csv.gz'), 'wt', newline='', encoding='utf-8', compresslevel=9)
    wa = csv.writer(fa)
    wa.writerow(['id', 'orden', 'puesto_id', 'denominacion', 'plazas', 'origen'])
    for f in sorted(glob.glob(os.path.join(DATA, 'publicaciones', '*.csv'))):
        with open(f, newline='', encoding='utf-8') as fh:
            for r in csv.DictReader(fh):
                total += 1
                ec = es_convocatoria(r)
                items, maximo = items_de(r)
                orden, hallados = 0, []
                for n, txt, origen in items:
                    t = QUITAR.sub(' ', normalizar(txt))
                    res = buscar(t, ents, maximo)
                    for pid, a, b in res:
                        if any(h[0] == pid for h in hallados):
                            continue
                        orden += 1
                        den = denominacion_corta(txt) if origen in ('plazas', 'epigrafe') or len(items) > 1 or maximo == 3 else t[max(0, a - 30):b + 30].strip()
                        wa.writerow([r['id'], orden, pid, den, n if len(res) == 1 else '', origen])
                        hallados.append((pid, n if len(res) == 1 else 0, den))
                    if not res and ec and origen != 'epigrafe' and (origen == 'plazas' or maximo == 3):
                        sin[denominacion_corta(txt)] += 1
                if hallados:
                    pubs_ok += 1
                if ec:
                    conv += 1
                    por_bol[r['boletin']][0] += 1
                    if hallados:
                        conv_ok += 1
                        por_bol[r['boletin']][1] += 1
                    vistos = set()
                    for pid, n, den in hallados:
                        # cuenta para el puesto y sus antecesores (un cuerpo AGE suma también en su puesto genérico)
                        p = pid
                        while p:
                            if p not in vistos:
                                s = stats[p]
                                s['conv'] += 1
                                s['plazas'] += n or 0
                                if r['entidad_uid']:
                                    s['ent'].add(r['entidad_uid'])
                                s['anios'][r['fecha'][:4]] += 1
                                vistos.add(p)
                            p = por_id[p]['padre']
                        alias[pid][den] += 1
    fa.close()

    campos = ['id', 'nombre', 'padre', 'familia', 'ambito', 'personal', 'grupo', 'titulacion', 'cno', 'cno_denominacion', 'fuente',
              'convocatorias', 'plazas_conocidas', 'entidades', 'por_anio', 'denominaciones_frecuentes', 'patrones']
    cno = {}
    with open(os.path.join(SALIDA, 'cno11.csv'), newline='', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            cno[r['codigo']] = r['denominacion']
    with open(os.path.join(SALIDA, 'catalogo.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        for e in CATALOGO:
            s = stats.get(e['id'], {'conv': 0, 'plazas': 0, 'ent': set(), 'anios': {}})
            assert not e['cno'] or e['cno'] in cno, (e['id'], e['cno'])
            w.writerow({**{k: e[k] for k in ('id', 'nombre', 'padre', 'familia', 'ambito', 'personal', 'grupo', 'titulacion', 'cno', 'fuente')},
                        'cno_denominacion': cno.get(e['cno'], ''),
                        'convocatorias': s['conv'], 'plazas_conocidas': s['plazas'], 'entidades': len(s['ent']),
                        'por_anio': ' '.join(f'{a}:{n}' for a, n in sorted(s['anios'].items())),
                        'denominaciones_frecuentes': ' | '.join(d for d, _ in alias[e['id']].most_common(8)),
                        'patrones': ' ; '.join(e['patrones'])})
    with open(os.path.join(SALIDA, 'alias.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['puesto_id', 'denominacion', 'veces'])
        for e in CATALOGO:
            for d, n in alias[e['id']].most_common(60):
                if n >= 2 and d:
                    w.writerow([e['id'], d, n])
    with open(os.path.join(SALIDA, 'sin_asignar.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['denominacion', 'veces'])
        for d, n in sin.most_common(3000):
            w.writerow([d, n])
    resumen = {'publicaciones': total, 'publicaciones_con_puesto': pubs_ok, 'convocatorias_empleo': conv, 'convocatorias_con_puesto': conv_ok,
               'cobertura_convocatorias': round(conv_ok / max(conv, 1), 4), 'puestos_catalogo': len(CATALOGO),
               'por_boletin': {b: {'convocatorias': v[0], 'con_puesto': v[1], 'cobertura': round(v[1] / max(v[0], 1), 3)} for b, v in sorted(por_bol.items())}}
    with open(os.path.join(SALIDA, 'resumen.json'), 'w', encoding='utf-8') as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in resumen.items() if k != 'por_boletin'}, ensure_ascii=False), file=sys.stderr)


if __name__ == '__main__':
    main()
