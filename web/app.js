{
'use strict';
// ---------- utilidades ----------
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nf = new Intl.NumberFormat('es-ES');
const fmt = n => nf.format(Math.round(n));
const pct = (a, b) => b ? (100 * a / b).toLocaleString('es-ES', {maximumFractionDigits: 1}) + ' %' : '–';
const norm = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const MESES_L = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
const store = {get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}}, set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
function aviso(t){const a=$('#aviso');a.textContent=t;a.hidden=false;clearTimeout(aviso.t);aviso.t=setTimeout(()=>a.hidden=true,3600)}
const fechaTxt = s => s.split('-').reverse().join('/');
const DIA0MS = Date.UTC(2021, 0, 1);
const isoDia = d => new Date(DIA0MS + d * 864e5).toISOString().slice(0, 10);
const diaIso = s => Math.round((Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) - DIA0MS) / 864e5);
const HOY = (() => { const x = new Date(); return Math.round((Date.UTC(x.getFullYear(), x.getMonth(), x.getDate()) - DIA0MS) / 864e5); })();
const DIAS_S = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom'];
const fechaLarga = d => { const x = new Date(DIA0MS + d * 864e5); return `${x.getUTCDate()} de ${MESES_L[x.getUTCMonth()]} de ${x.getUTCFullYear()}`; };

// ---------- etiquetas ----------
const L = {
  ambito:{local:'Local',autonomico:'Autonómico',estatal:'Estatal',universidades:'Universidades',otras_instituciones:'Otras instituciones',sin_determinar:'Sin determinar'},
  acto:{convocatoria:'Convocatoria',admitidos:'Lista de admitidos',tribunal:'Tribunal',resultado:'Resultado / aprobados',nombramiento:'Nombramiento',correccion:'Corrección',oferta_empleo:'Oferta de empleo público',bolsa:'Bolsa de empleo',otro:'Otro'},
  proceso:{ingreso:'Ingreso (nuevo empleo)',provision_puestos:'Provisión de puestos (movilidad)',docente_universitario:'Docente universitario',otro:'Otro'},
  sistema:{'concurso-oposicion':'Concurso-oposición',concurso:'Concurso',oposicion:'Oposición',libre_designacion:'Libre designación'},
  turno:{libre:'Libre',promocion_interna:'Promoción interna',discapacidad:'Reserva discapacidad',movilidad:'Movilidad'},
  personal:{funcionario:'Funcionario',laboral:'Laboral',estatutario:'Estatutario',docente_universitario:'Docente universitario',alta_direccion:'Alta dirección'},
  duracion:{fijo:'Fijo / de carrera',temporal:'Temporal, interino o bolsa'},
  grupo:{AP:'Agrupaciones profesionales (E)'},
  familia:{'':'Sin clasificar',administracion_general:'Administración y gestión',oficios_mantenimiento:'Oficios, conserjería y mantenimiento',policia_seguridad:'Policía y seguridad',ingenieria_arquitectura:'Ingeniería, arquitectura y medio ambiente',educacion_infancia:'Educación e infancia',docencia_universitaria:'Docencia universitaria e investigación',servicios_sociales:'Servicios sociales y empleo',sanidad:'Sanidad',informatica:'Informática y telecomunicaciones',deporte_cultura_turismo:'Deporte, cultura, bibliotecas y turismo',habilitados_nacionales:'Secretaría, intervención y tesorería',bomberos_emergencias:'Bomberos, emergencias y forestales',justicia:'Justicia',fuerzas_armadas:'Fuerzas Armadas y Guardia Civil',investigacion:'Investigación'},
  tipo:{ayuntamiento:'Ayuntamiento',entidad_local_menor:'Entidad local menor',sociedad_mercantil:'Sociedad mercantil',fundacion:'Fundación',mancomunidad:'Mancomunidad',organismo_autonomo:'Organismo autónomo',consorcio:'Consorcio',comunidad_regantes:'Comunidad de regantes',organismo_publico:'Organismo público',organismo_local:'Organismo local',agencia:'Agencia',entidad_derecho_publico:'Entidad de derecho público',comarca:'Comarca',entidad_publica_empresarial:'Entidad pública empresarial',institucion_estatutaria:'Institución estatutaria',universidad:'Universidad',otro_ente_publico:'Otro ente público',diputacion:'Diputación',agrupacion_local:'Agrupación local',autoridad_portuaria:'Autoridad portuaria',ministerio:'Ministerio',mutua_colaboradora_ss:'Mutua colaboradora SS',comunidad_autonoma:'Comunidad autónoma',servicio_de_salud:'Servicio de salud',cabildo_consell_insular:'Cabildo / consell insular',servicio_publico_empleo:'Servicio público de empleo',otra_institucion_sin_lucro:'Institución sin lucro',autoridad_independiente:'Autoridad independiente',area_metropolitana:'Área metropolitana',ciudad_autonoma:'Ciudad autónoma',entidad_gestora_seguridad_social:'Entidad gestora SS',agencia_estatal:'Agencia estatal',banco_de_espana:'Banco de España'},
  estab:{1:'Sí',0:'No'}
};
const NC = '·';
const lab = (k, v) => v === NC || (v === '' && k !== 'familia') ? 'No consta' : (L[k] && L[k][v]) || v;

// ---------- estado ----------
let CAT = [], CATID = new Map();
const puestoNom = v => v === NC ? 'Sin asignar' : (CAT[(CATID.get(v) || 0) - 1] || [, v])[1];
let M, E, AL, C = {}, FI = null, N = 0, NE = 0;
const F0 = () => ({q: '', ent: -1, alias: -1, dep: true, desde: 0, hasta: 0, pmin: '', pmax: '', unica: true, sel: {}});
// por defecto, el año en curso (o el último con datos)
const anyoDef = () => Math.min(D.maxA, Math.max(D.minA, new Date().getFullYear()));
const Fdef = () => Object.assign(F0(), {desde: anyoDef(), hasta: anyoDef()});
let F = F0();
let metrica = store.get('mep-metrica') || 'conv';
let R = null;
let ordenPub = store.get('mep-orden') || 'reciente';
let vista = 'panel', pagPub = 0, pagEnt = 0, qEnt = '', soloConPub = true;

// ---------- carga ----------
async function bajar(url, peso, done, bin) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ': ' + r.status);
  let u;
  if (!r.body || !r.body.getReader) { u = new Uint8Array(await r.arrayBuffer()); done(peso); }
  else {
    const rd = r.body.getReader(), partes = []; let n = 0;
    for (;;) { const {done: fin, value} = await rd.read(); if (fin) break; partes.push(value); n += value.length; done(Math.min(n, peso)); }
    u = new Uint8Array(n); let o = 0; for (const p of partes) { u.set(p, o); o += p.length; }
  }
  if (!bin) return JSON.parse(new TextDecoder().decode(u));
  const b = atob(new TextDecoder().decode(u)), out = new Uint8Array(b.length);
  for (let j = 0; j < b.length; j++) out[j] = b.charCodeAt(j);
  return out.buffer;
}
const PESOS = {meta: 0.9e6, ent: 3.4e6, bin: 9.9e6, al: 1.2e6};
const prog = {meta: 0, ent: 0, bin: 0, al: 0};
function pinta() {
  const tot = PESOS.meta + PESOS.ent + PESOS.bin + PESOS.al, n = prog.meta + prog.ent + prog.bin + prog.al;
  $('#carga-bar').style.width = Math.min(100, 100 * n / tot) + '%';
  $('#carga-txt').textContent = `Descargando datos: ${(n / 1e6).toLocaleString('es-ES', {maximumFractionDigits: 1})} MB de unos ${(tot / 1e6).toFixed(0)} MB…`;
}
async function cargar() {
  let buf;
  try {
    const f = k => n => { prog[k] = n; pinta(); };
    [M, E, buf, AL] = await Promise.all([bajar('datos/meta.json', PESOS.meta, f('meta')), bajar('datos/entidades.json', PESOS.ent, f('ent')), bajar('datos/pub.b64.txt', PESOS.bin, f('bin'), true), bajar('datos/alias.json', PESOS.al, f('al')).catch(() => ({curados: [], nombres: []}))]);
  } catch (e) {
    $('#carga-txt').textContent = 'No se pudieron cargar los datos (' + e.message + '). Abre la web desde un servidor (no como fichero local).';
    return;
  }
  $('#carga-txt').textContent = 'Preparando…';
  await new Promise(r => setTimeout(r, 20));
  preparar(buf);
  $('#carga').hidden = true; $('#app').hidden = false; $('#abre-filtros').hidden = false;
  F = Fdef();
  const g = store.get('mep-filtros3'); if (g && g.sel) F = Object.assign(F0(), g, {desde: Math.max(D.minA, g.desde || D.minA), hasta: Math.min(D.maxA, g.hasta || D.maxA)});
  if (F.alias >= D.alias.length) F.alias = -1;
  if (!F.desde) F.desde = anyoDef(); if (!F.hasta) F.hasta = anyoDef();
  montarFiltros();
  ruta();
  addEventListener('hashchange', ruta);
}

// ---------- preparación ----------
const D = {};
let FACETAS, FK;
function preparar(buf) {
  N = M.n; NE = E.length;
  for (const [k, t, off] of M.bin) C[k] = t === 'u16' ? new Uint16Array(buf, off, N) : new Uint8Array(buf, off, N);
  const d = M.dic;
  CAT = M.catalogo || []; CATID = new Map(CAT.map((c, j) => [c[0], j + 1]));
  D.catNorm = CAT.map((c, j) => norm(c[1]) + ' | ' + ((M.catalogo_alias || [])[j] || ''));
  // fechas
  const d0 = new Date(M.dia0 + 'T12:00:00Z'); let maxDia = 0; for (let i = 0; i < N; i++) if (C.dia[i] > maxDia) maxDia = C.dia[i];
  D.dAnyo = new Uint16Array(maxDia + 1); D.dMes = new Uint8Array(maxDia + 1); D.dMD = new Uint16Array(maxDia + 1);
  for (let j = 0; j <= maxDia; j++) { const x = new Date(d0.getTime() + j * 864e5); D.dAnyo[j] = x.getUTCFullYear(); D.dMes[j] = x.getUTCMonth(); D.dMD[j] = (x.getUTCMonth() + 1) * 100 + x.getUTCDate(); }
  D.minA = D.dAnyo[C.dia[0]]; D.maxA = D.dAnyo[maxDia];
  D.ultima = M.ultima_publicacion;
  D.primerDiaAnyo = a => Math.round((Date.UTC(a, 0, 1) - Date.UTC(2021, 0, 1)) / 864e5);
  // convocatoria de empleo: tipo convocatoria y no provisión de puestos
  const iConv = d.tipo_acto.indexOf('convocatoria'), iProv = d.proceso.indexOf('provision_puestos');
  D.conv = new Uint8Array(N); for (let i = 0; i < N; i++) D.conv[i] = C.acto[i] === iConv && C.proceso[i] !== iProv ? 1 : 0;
  // facetas por entidad
  const ccaaKeys = [NC, 'EST', ...Object.keys(M.ccaa)], ccaaIdx = new Map(ccaaKeys.map((k, j) => [k, j]));
  const provKeys = [NC, ...Object.keys(M.provincias)], provIdx = new Map(provKeys.map((k, j) => [k, j]));
  const entC = {ccaa: new Uint8Array(NE + 1), prov: new Uint8Array(NE + 1), ambito: new Uint8Array(NE + 1), tipo: new Uint8Array(NE + 1)};
  for (let e = 0; e < NE; e++) { const x = E[e]; entC.ccaa[e] = ccaaIdx.get(x[4] || 'EST') ?? 0; entC.prov[e] = provIdx.get(x[5] || NC) ?? 0; entC.ambito[e] = x[3] + 1; entC.tipo[e] = x[2] + 1; }
  D.entC = entC;
  const ent = i => { const e = C.ent[i]; return e === 65535 ? NE : e; };
  const tok = arr => arr.map(s => s ? s.split('|') : [NC]);
  const uno = arr => arr.map(s => [s === '' ? NC : s]);
  const mk = (k, t, keys, code, labf, extra = {}) => Object.assign({k, t, keys, code, lab: labf}, extra);
  FACETAS = [
    mk('ccaa', 'Comunidad autónoma', ccaaKeys.map(x => [x]), i => entC.ccaa[ent(i)], ccaaNom, {abierta: true}),
    mk('prov', 'Provincia', provKeys.map(x => [x]), i => entC.prov[ent(i)], provNom),
    mk('fuente', 'Fuente', uno(d.boletin), i => C.boletin[i], fuenteNom, {abierta: true}),
    mk('duracion', 'Fijo o temporal', uno(d.duracion), i => C.duracion[i], v => lab('duracion', v), {abierta: true}),
    mk('ambito', 'Ámbito de la entidad', [[NC], ...d.ambito.map(x => [x])], i => entC.ambito[ent(i)], v => lab('ambito', v)),
    mk('tipo', 'Tipo de entidad', [[NC], ...d.tipo.map(x => [x])], i => entC.tipo[ent(i)], v => lab('tipo', v)),
    mk('puesto', 'Puesto (catálogo)', [[NC], ...CAT.map((c, j) => { const out = []; let k = j + 1, n = 0; while (k && n++ < 6) { out.push(CAT[k - 1][0]); k = CAT[k - 1][2]; } return out; })], i => C.catpuesto ? C.catpuesto[i] : 0, puestoNom, {abierta: true}),
    mk('familia', 'Familia profesional', d.familia.map(x => [x]), i => C.familia[i], v => lab('familia', v), {abierta: true}),
    mk('proceso', 'Proceso', uno(d.proceso), i => C.proceso[i], v => lab('proceso', v)),
    mk('acto', 'Tipo de publicación', uno(d.tipo_acto), i => C.acto[i], v => lab('acto', v)),
    mk('sistema', 'Sistema de acceso', tok(d.sistema), i => C.sistema[i], v => lab('sistema', v)),
    mk('turno', 'Turno', tok(d.turno), i => C.turno[i], v => lab('turno', v)),
    mk('personal', 'Tipo de personal', tok(d.personal), i => C.personal[i], v => lab('personal', v)),
    mk('grupo', 'Grupo / subgrupo', tok(d.grupos), i => C.grupos[i], v => lab('grupo', v)),
    mk('estab', 'Estabilización (Ley 20/2021)', [['0'], ['1']], i => C.estab[i], v => lab('estab', v)),
  ];
  FK = Object.fromEntries(FACETAS.map(f => [f.k, f]));
  if (!C.catpuesto) FACETAS.splice(FACETAS.indexOf(FK.puesto), 1);
  // códigos de fila precalculados para las facetas por entidad
  for (const f of FACETAS) if (['ccaa', 'prov', 'ambito', 'tipo'].includes(f.k)) { const a = new Uint8Array(N), src = entC[f.k]; for (let i = 0; i < N; i++) a[i] = src[ent(i)]; f.col = a; } else f.col = C[{puesto: 'catpuesto', fuente: 'boletin', duracion: 'duracion', familia: 'familia', proceso: 'proceso', acto: 'acto', sistema: 'sistema', turno: 'turno', personal: 'personal', grupo: 'grupos', estab: 'estab'}[f.k]];
  D.hijos = new Map();
  for (let i = 0; i < NE; i++) { const pd = E[i][7]; if (pd >= 0) { if (!D.hijos.has(pd)) D.hijos.set(pd, []); D.hijos.get(pd).push(i); } }
  D.entNorm = E.map(e => norm(e[1] + ' ' + (M.municipios[e[6]] || '')));
  prepararAlias();
  D.puNorm = M.puestos.map(norm);
  const nf2 = Object.keys(M.fuentes).length;
  $('#sub').textContent = `${fmt(NE)} entidades públicas y ${fmt(N)} publicaciones de empleo de ${nf2} fuentes: BOE, diarios autonómicos, boletines provinciales y webs (${D.minA}–${fechaTxt(D.ultima)})`;
}
// ---------- alias ----------
// AL.curados: [nombre, otros, entidad|-1, nota, n, filas en delta]; AL.nombres: [nombre, entidad, origen]
function prepararAlias() {
  D.alias = AL.curados.map(([n, otros, ent, nota, cnt, delta]) => { const rows = new Uint32Array(delta.length); let p = 0; delta.forEach((d, j) => { p += d; rows[j] = p; }); return {n, otros, ent, nota, cnt, rows, nombres: [n, ...otros], norm: [n, ...otros].map(norm), conPatron: !!delta.length && !(ent >= 0 && rows.every(i => C.ent[i] === ent))}; });
  // alias por entidad: para buscar (q) solo los que son la propia entidad; para elegir entidad, todos
  D.entAlias = Array.from({length: NE}, () => []);
  for (const [n, e, o] of AL.nombres) D.entAlias[e].push({n, o, norm: norm(n)});
  D.alias.forEach((a, j) => { if (a.ent >= 0) for (const n of a.nombres) D.entAlias[a.ent].push({n, o: a.conPatron ? 'incluye' : 'curado', norm: norm(n), j}); });
  D.entNormQ = D.entNorm.map((t, e) => t + ' ' + D.entAlias[e].filter(x => x.o !== 'organo' && x.o !== 'incluye').map(x => x.norm).join(' '));
  D.entNormBusca = D.entNorm.map((t, e) => t + ' ' + D.entAlias[e].map(x => x.norm).join(' '));
}
// puntuación de una entidad para una búsqueda: nombre o alias exacto > frase en nombre o alias común > frase en órgano > palabras sueltas
function puntuaEnt(e, qn, ws) {
  const nom = norm(E[e][1]);
  if (!ws.every(w => D.entNormBusca[e].includes(w))) return 0;
  let best = 0;
  if (nom === qn) return 6;
  if (nom.includes(qn)) best = 4;
  for (const x of D.entAlias[e]) {
    if (x.norm === qn) return x.o === 'organo' ? 5 : 5.5;
    if (x.norm.includes(qn)) best = Math.max(best, x.o === 'organo' ? 2.5 : 3.5);
    else if (ws.every(w => x.norm.includes(w))) best = Math.max(best, x.o === 'organo' ? 1 : 1.5);
  }
  if (!best && ws.every(w => D.entNorm[e].includes(w))) best = 2;
  return best;
}
function aliasDeEnt(e, q) {
  const qn = norm(q).trim(); const ws = qn.split(/\s+/).filter(Boolean); if (!ws.length || ws.every(w => D.entNorm[e].includes(w))) return null;
  return D.entAlias[e].find(x => x.norm === qn) || D.entAlias[e].find(x => x.norm.includes(qn)) || D.entAlias[e].find(x => ws.every(w => x.norm.includes(w))) || null;
}
function aliasQueCoinciden(q) {
  q = norm(q).trim(); if (q.length < 2) return [];
  const exact = [], parcial = [];
  D.alias.forEach((a, j) => { if (a.norm.some(n => n === q)) exact.push(j); else if (q.length >= 4 && a.norm.some(n => n.includes(q) || (n.length >= 4 && new RegExp('\\b' + n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b').test(q)))) parcial.push(j); });
  return [...exact, ...parcial].slice(0, 4);
}
let aliasSet = {j: -1, s: null};
function filasAlias(j) { if (aliasSet.j !== j) { const s = new Uint8Array(N); for (const i of D.alias[j].rows) s[i] = 1; aliasSet = {j, s}; } return aliasSet.s; }

const ccaaNom = c => c === 'EST' ? 'Ámbito estatal (sin territorio)' : c === NC ? 'Sin entidad' : M.ccaa[c] || c;
const provNom = c => c === NC ? 'Sin provincia' : (M.provincias[c] || [c])[0];
const fuenteNom = c => c === 'boe' ? 'BOE' : c === 'web' ? 'Webs de las entidades' : M.boletines[c] ? (c.startsWith('bop-') ? 'BOP ' + provNom(c.slice(4)) : M.boletines[c][0]) : c;
function lugarEnt(e) {
  const out = [];
  if (e[6] && M.municipios[e[6]]) out.push(M.municipios[e[6]]);
  if (e[5] && M.provincias[e[5]] && M.provincias[e[5]][0] !== out[0]) out.push(M.provincias[e[5]][0]);
  if (e[4] && M.ccaa[e[4]] && !out.includes(M.ccaa[e[4]])) out.push(M.ccaa[e[4]]);
  return out.join(', ') || (M.dic.ambito[e[3]] === 'estatal' ? 'Ámbito estatal' : '');
}
const fechaDe = i => { const x = new Date(Date.UTC(2021, 0, 1) + C.dia[i] * 864e5); return x.toISOString().slice(0, 10); };

// ---------- textos (bajo demanda) ----------
const trozos = new Map();
function cargarTextos(filas) {
  const need = [...new Set([...filas].map(i => Math.floor(i / M.trozo)))].filter(t => !trozos.has(t));
  return Promise.all(need.map(t => { const p = fetch(`datos/textos/${String(t).padStart(3, '0')}.json`).then(r => r.json()).catch(() => null); trozos.set(t, p); return p; }))
    .then(() => Promise.all([...new Set([...filas].map(i => Math.floor(i / M.trozo)))].map(async t => [t, await trozos.get(t)])))
    .then(xs => { for (const [t, v] of xs) if (v) trozos.set(t, v); else trozos.delete(t); });
}
function textoFila(i) { const t = trozos.get(Math.floor(i / M.trozo)); return Array.isArray(t) ? t[i % M.trozo] : null; }
const urlFila = x => x && x[1] ? 'https://' + x[1].replace(/^\/\//, '') : '';

// ---------- filtrado ----------
function entSet() {
  if (F.ent < 0) return null;
  const s = new Set([F.ent]);
  if (F.dep) { const pila = [F.ent]; while (pila.length) { const x = pila.pop(); for (const h of D.hijos.get(x) || []) if (!s.has(h)) { s.add(h); pila.push(h); } } }
  return s;
}
let cacheQ = {q: null};
function prepQ() {
  const q = norm(F.q).trim();
  if (cacheQ.q === q) return cacheQ;
  const ws = q ? q.split(/\s+/) : [];
  const al = aliasQueCoinciden(q); let ar = null; if (al.length) { ar = new Uint8Array(N); for (const j of al) for (const i of D.alias[j].rows) ar[i] = 1; }
  cacheQ = {q, al, ar, ws: ws.map(w => { const e = new Uint8Array(NE + 1), p = new Uint8Array(M.puestos.length); for (let j = 0; j < NE; j++) if (D.entNormQ[j].includes(w)) e[j] = 1; for (let j = 1; j < p.length; j++) if (D.puNorm[j].includes(w)) p[j] = 1; const c = new Uint8Array(CAT.length + 1); D.catNorm.forEach((t, j) => { if (t.includes(w)) c[j + 1] = 1; }); return {e, p, c}; })};
  return cacheQ;
}
function filtrar() {
  const act = FACETAS.filter(f => F.sel[f.k] && F.sel[f.k].length).map(f => { const s = new Set(F.sel[f.k]); return {f, ok: Uint8Array.from(f.keys, ks => ks.some(x => s.has(x)) ? 1 : 0)}; });
  const Q = prepQ(), es = entSet(), AS = F.alias >= 0 ? filasAlias(F.alias) : null;
  const d1 = D.primerDiaAnyo(F.desde), d2 = D.primerDiaAnyo(F.hasta + 1) - 1;
  const pmin = F.pmin === '' ? 0 : +F.pmin, pmax = F.pmax === '' ? 65534 : +F.pmax, usaPl = F.pmin !== '' || F.pmax !== '';
  const cnt = FACETAS.map(f => new Uint32Array(f.keys.length));
  const idx = new Uint32Array(N); let n = 0; const dups = [];
  const nF = FACETAS.length, nA = act.length, colsA = act.map(a => a.f.col), oks = act.map(a => a.ok), posA = act.map(a => FACETAS.indexOf(a.f));
  const cols = FACETAS.map(f => f.col);
  for (let i = 0; i < N; i++) {
    const dd = C.dia[i]; if (dd < d1 || dd > d2) continue;
    const esDup = F.unica && C.dup[i];
    const e = C.ent[i];
    if (es && !es.has(e)) continue;
    if (usaPl) { const p = C.plazas[i]; if (p === 65535 || p < pmin || p > pmax) continue; }
    if (AS && !AS[i]) continue;
    if (Q.ws.length && !(Q.ar && Q.ar[i])) { const ee = e === 65535 ? NE : e, pu = C.puesto[i]; let ok = true; const cp = C.catpuesto ? C.catpuesto[i] : 0; for (const w of Q.ws) if (!w.e[ee] && !w.p[pu] && !w.c[cp]) { ok = false; break; } if (!ok) continue; }
    let fallo = -1, nf = 0;
    for (let a = 0; a < nA; a++) if (!oks[a][colsA[a][i]]) { nf++; fallo = posA[a]; if (nf > 1) break; }
    if (esDup) { if (nf === 0) dups.push(i); continue; }
    if (nf === 0) { idx[n++] = i; for (let f = 0; f < nF; f++) cnt[f][cols[f][i]]++; }
    else if (nf === 1) cnt[fallo][cols[fallo][i]]++;
  }
  const cuentas = {};
  FACETAS.forEach((f, j) => { const m = new Map(); const c = cnt[j]; for (let k = 0; k < c.length; k++) if (c[k]) for (const x of f.keys[k]) m.set(x, (m.get(x) || 0) + c[k]); cuentas[f.k] = m; });
  R = {idx: idx.subarray(0, n), dups: Uint32Array.from(dups), cuentas};
  store.set('mep-filtros3', F);
}

// ---------- panel de filtros ----------
const abiertas = new Set();
const verTodo = new Set();
function montarFiltros() {
  for (const f of FACETAS) if (f.abierta) abiertas.add(f.k);
  const ops = []; for (let a = D.minA; a <= D.maxA; a++) ops.push(`<option value="${a}">${a}</option>`);
  $('#desde').innerHTML = ops.join(''); $('#hasta').innerHTML = ops.join('');
  montarFiltros2();
  let tq; $('#q').addEventListener('input', e => { clearTimeout(tq); tq = setTimeout(() => { F.q = e.target.value; pagPub = 0; todo(); }, 250); });
  $('#desde').addEventListener('change', e => { F.desde = +e.target.value; if (F.hasta < F.desde) F.hasta = F.desde; montarFiltros2(); todo(); });
  $('#hasta').addEventListener('change', e => { F.hasta = +e.target.value; if (F.desde > F.hasta) F.desde = F.hasta; montarFiltros2(); todo(); });
  for (const k of ['pmin', 'pmax']) $('#' + k).addEventListener('change', e => { F[k] = e.target.value; todo(); });
  $('#unica').addEventListener('change', e => { F.unica = e.target.checked; todo(); });
  $('#limpiar').addEventListener('click', () => { F = Fdef(); montarFiltros2(); todo(); });
  $('#anyos-rap').addEventListener('click', e => { const b = e.target.closest('[data-anyos]'); if (!b) return; const v = b.dataset.anyos;
    if (v === 'todo') { F.desde = D.minA; F.hasta = D.maxA; } else { F.desde = F.hasta = +v; } pagPub = 0; montarFiltros2(); todo(); });
  $('#facetas').addEventListener('change', e => {
    const c = e.target.closest('input[data-f]'); if (!c) return;
    const k = c.dataset.f, v = c.value; const s = new Set(F.sel[k] || []);
    c.checked ? s.add(v) : s.delete(v); F.sel[k] = [...s];
    if (k === 'ccaa') F.sel.prov = (F.sel.prov || []).filter(p => !s.size || s.has((M.provincias[p] || [])[1]));
    pagPub = 0; todo();
  });
  $('#facetas').addEventListener('toggle', e => { const d = e.target; if (d.dataset && d.dataset.k) d.open ? abiertas.add(d.dataset.k) : abiertas.delete(d.dataset.k); }, true);
  $('#facetas').addEventListener('click', e => { const b = e.target.closest('[data-mas]'); if (!b) return; verTodo.has(b.dataset.mas) ? verTodo.delete(b.dataset.mas) : verTodo.add(b.dataset.mas); pintarFacetas(); });
  $('#chips').addEventListener('click', e => {
    const c = e.target.closest('.chip'); if (!c) return; const k = c.dataset.k, v = c.dataset.v;
    if (k === 'q') F.q = ''; else if (k === 'alias') F.alias = -1; else if (k === 'ent') F.ent = -1; else if (k === 'anyos') { F.desde = D.minA; F.hasta = D.maxA; }
    else if (k === 'plazas') F.pmin = F.pmax = ''; else if (k === 'unica') F.unica = true; else F.sel[k] = (F.sel[k] || []).filter(x => x !== v);
    montarFiltros2(); todo();
  });
  $('#abre-filtros').addEventListener('click', () => $('#filtros').classList.toggle('abierto'));
  montarBuscaEnt();
}
function montarFiltros2() { const ad = anyoDef(); $('#anyos-rap').innerHTML = [[ad, `${ad} (año en curso)`], [ad - 1, String(ad - 1)], ['todo', `Todos (${D.minA}–${D.maxA})`]].filter(([v]) => v === 'todo' || v >= D.minA).map(([v, t]) => `<button type="button" data-anyos="${v}" class="${(v === 'todo' ? F.desde === D.minA && F.hasta === D.maxA : F.desde === v && F.hasta === v) ? 'on' : ''}">${t}</button>`).join(''); $('#desde').value = F.desde; $('#hasta').value = F.hasta; $('#q').value = F.q; $('#pmin').value = F.pmin; $('#pmax').value = F.pmax; $('#unica').checked = F.unica; }

function montarBuscaEnt() {
  const box = $('#f-entidad');
  const pinta = () => {
    if (F.ent >= 0) {
      const e = E[F.ent], nh = (D.hijos.get(F.ent) || []).length;
      box.innerHTML = `<div class="ent-sel"><span class="tag badge">Entidad</span> <b>${esc(e[1])}</b><br><button class="btn-txt" data-a="ver" type="button">Ver ficha</button> · <button class="btn-txt" data-a="quitar" type="button">Quitar</button>${nh ? `<label><input type="checkbox" data-a="dep" ${F.dep ? 'checked' : ''}> Incluir sus ${fmt(nh)} entidades dependientes</label>` : ''}</div>`;
    } else if (!box.querySelector('#qent')) box.innerHTML = `<label class="busca"><span>Entidad concreta</span><input id="qent" class="form-control" type="search" placeholder="Ayuntamiento de…, Ministerio de…" autocomplete="off" list="lent"></label><datalist id="lent"></datalist>`;
  };
  box.addEventListener('click', e => { const a = e.target.dataset.a; if (a === 'quitar') { F.ent = -1; box.innerHTML = ''; todo(); } if (a === 'ver') abrirFicha(F.ent); });
  box.addEventListener('change', e => {
    if (e.target.dataset.a === 'dep') { F.dep = e.target.checked; todo(); return; }
    if (e.target.id === 'qent') { if (elegirAlias(e.target.value)) return; const i = buscarEntExacta(e.target.value); if (i >= 0) { F.ent = i; todo(); } }
  });
  box.addEventListener('input', e => {
    if (e.target.id !== 'qent') return;
    if (elegirAlias(e.target.value)) return;
    const i = buscarEntExacta(e.target.value); if (i >= 0) { F.ent = i; todo(); return; }
    const q = norm(e.target.value).trim(); if (q.length < 3) return;
    const ws = q.split(/\s+/), out = [], sc = new Float32Array(NE);
    for (let j = 0; j < NE; j++) { const v = puntuaEnt(j, q, ws); if (v) { sc[j] = v; out.push(j); } }
    out.sort((a, b) => sc[b] - sc[a] || E[b][10] - E[a][10]);
    const al = aliasQueCoinciden(q).filter(j => D.alias[j].conPatron || D.alias[j].ent < 0);
    $('#lent').innerHTML = al.map(j => `<option value="${esc(D.alias[j].n)}: publicaciones que lo mencionan · alias-${j}">`).join('') + out.slice(0, 30).map(j => { const a = aliasDeEnt(j, q); return `<option value="${esc(E[j][1])}${a ? ` (${esc(a.n)})` : ''} · ${esc(E[j][0])}">`; }).join('');
  });
  montarBuscaEnt.pinta = pinta; pinta();
}
function elegirAlias(v) { const m = String(v).match(/·\s*alias-(\d+)$/); if (!m) return false; F.alias = +m[1]; pagPub = 0; $('#qent').value = ''; todo(); return true; }
function buscarEntExacta(v) { const m = String(v).match(/·\s*(es-[\w-]+)$/); if (!m) return -1; return E.findIndex(e => e[0] === m[1]); }

function pintarFacetas() {
  const ccaaSel = new Set(F.sel.ccaa || []);
  $('#facetas').innerHTML = FACETAS.map(f => {
    let vals = [...R.cuentas[f.k].entries()];
    const sel = new Set(F.sel[f.k] || []);
    for (const s of sel) if (!R.cuentas[f.k].has(s)) vals.push([s, 0]);
    if (f.k === 'prov' && ccaaSel.size) vals = vals.filter(([v]) => sel.has(v) || ccaaSel.has((M.provincias[v] || [])[1]));
    vals.sort((a, b) => b[1] - a[1] || String(f.lab(a[0])).localeCompare(f.lab(b[0]), 'es'));
    const lim = verTodo.has(f.k) ? vals.length : 8;
    const ops = vals.slice(0, lim).map(([v, n]) => `<label class="op ${n ? '' : 'cero'}"><input class="form-check-input" type="checkbox" data-f="${f.k}" value="${esc(v)}" ${sel.has(v) ? 'checked' : ''}><b>${esc(f.lab(v))}</b><small>${fmt(n)}</small></label>`).join('');
    const mas = vals.length > 8 ? `<button class="btn-txt mas" type="button" data-mas="${f.k}">${verTodo.has(f.k) ? 'Ver menos' : `Ver las ${vals.length}`}</button>` : '';
    return `<details class="faceta" data-k="${f.k}" ${abiertas.has(f.k) || sel.size ? 'open' : ''}><summary>${f.t}${sel.size ? `<em>${sel.size}</em>` : ''}</summary>${ops || '<p class="nota">Sin valores con estos filtros.</p>'}${mas}</details>`;
  }).join('');
}
function descFiltros() {
  const out = [];
  if (F.desde !== D.minA || F.hasta !== D.maxA) out.push({k: 'anyos', t: F.desde === F.hasta ? `Año ${F.desde}` : `${F.desde}–${F.hasta}`});
  if (F.ent >= 0) out.push({k: 'ent', t: E[F.ent][1] + (F.dep && (D.hijos.get(F.ent) || []).length ? ' y dependientes' : '')});
  if (F.alias >= 0) out.push({k: 'alias', t: `${D.alias[F.alias].n} (alias)`});
  if (F.q) out.push({k: 'q', t: `«${F.q}»`});
  if (F.pmin !== '' || F.pmax !== '') out.push({k: 'plazas', t: `Plazas ${F.pmin || 0}–${F.pmax || '∞'}`});
  if (!F.unica) out.push({k: 'unica', t: 'Incluye extractos repetidos del BOE'});
  for (const f of FACETAS) for (const v of F.sel[f.k] || []) out.push({k: f.k, v, t: `${f.t}: ${f.lab(v)}`});
  return out;
}
function pintarChips() { $('#chips').innerHTML = descFiltros().map(c => `<button class="chip badge" type="button" data-k="${c.k}" data-v="${esc(c.v || '')}" title="Quitar filtro">${esc(c.t)}</button>`).join(''); }
function toggleSel(k, v) { const s = new Set(F.sel[k] || []); s.has(v) ? s.delete(v) : s.add(v); F.sel[k] = [...s]; pagPub = 0; todo(); }

// ---------- agregados ----------
function agregar(idx) {
  const nF = FACETAS.length, acc = FACETAS.map(f => new Float64Array(f.keys.length * 3));
  const A = {n: idx.length, conv: 0, plazas: 0, convConPlazas: 0, estab: 0, temp: 0, ent: new Float64Array((NE + 1) * 3), anyo: new Map(), mesAnyo: new Map(), mes: Array.from({length: 12}, () => [0, 0, 0]), puesto: new Map(), catp: new Map()};
  const iTemp = M.dic.duracion.indexOf('temporal');
  const add = (m, k, c, p) => { let r = m.get(k); if (!r) m.set(k, r = [0, 0, 0]); r[0]++; r[1] += c; r[2] += p; };
  const cols = FACETAS.map(f => f.col);
  for (let j = 0; j < idx.length; j++) {
    const i = idx[j], c = D.conv[i], pl = C.plazas[i], p = c && pl !== 65535 ? pl : 0;
    if (c) { A.conv++; A.plazas += p; if (pl !== 65535) A.convConPlazas++; if (C.estab[i]) A.estab++; if (C.duracion[i] === iTemp) A.temp++; }
    const e = C.ent[i] === 65535 ? NE : C.ent[i]; A.ent[e * 3]++; A.ent[e * 3 + 1] += c; A.ent[e * 3 + 2] += p;
    const dd = C.dia[i], a = D.dAnyo[dd], m = D.dMes[dd];
    add(A.anyo, a, c, p); add(A.mesAnyo, a * 100 + m, c, p);
    const ms = A.mes[m]; ms[0]++; ms[1] += c; ms[2] += p;
    if (c && C.puesto[i]) add(A.puesto, C.puesto[i], c, p);
    if (C.catpuesto && C.catpuesto[i]) add(A.catp, C.catpuesto[i], c, p);
    for (let f = 0; f < nF; f++) { const k = cols[f][i] * 3, x = acc[f]; x[k]++; x[k + 1] += c; x[k + 2] += p; }
  }
  A.by = {};
  FACETAS.forEach((f, j) => { const m = new Map(), x = acc[j]; for (let k = 0; k < f.keys.length; k++) if (x[k * 3]) for (const key of f.keys[k]) { let r = m.get(key); if (!r) m.set(key, r = [0, 0, 0]); r[0] += x[k * 3]; r[1] += x[k * 3 + 1]; r[2] += x[k * 3 + 2]; } A.by[f.k] = m; });
  A.entM = new Map(); for (let e = 0; e < NE; e++) if (A.ent[e * 3]) A.entM.set(e, [A.ent[e * 3], A.ent[e * 3 + 1], A.ent[e * 3 + 2]]);
  return A;
}
const MI = {pub: 0, conv: 1, plazas: 2};
const MNOM = {pub: 'publicaciones', conv: 'convocatorias de empleo', plazas: 'plazas convocadas (donde consta el número)'};
const orden = (m, k = metrica) => [...m.entries()].sort((a, b) => b[1][MI[k]] - a[1][MI[k]] || b[1][0] - a[1][0]);

function interanual(idx) {
  const ult = F.hasta, ant = ult - 1; if (ant < F.desde) return null;
  const lim = ult === D.maxA ? +D.ultima.slice(5).replace('-', '') : 1231;
  const r = {[ult]: [0, 0, 0], [ant]: [0, 0, 0]};
  for (let j = 0; j < idx.length; j++) { const i = idx[j], dd = C.dia[i], a = D.dAnyo[dd]; if (a !== ult && a !== ant) continue; if (D.dMD[dd] > lim) continue; const c = D.conv[i], x = r[a]; x[0]++; x[1] += c; x[2] += c && C.plazas[i] !== 65535 ? C.plazas[i] : 0; }
  return {ult, ant, r, parcial: lim !== 1231};
}
const delta = (a, b) => b ? (a - b) / b * 100 : null;
function txtDelta(d) { if (d == null || !isFinite(d)) return ''; return `${d >= 0 ? '+' : '−'}${Math.abs(d).toLocaleString('es-ES', {maximumFractionDigits: 0})} %`; }

// ---------- gráficos ----------
const tip = $('#tip');
function muestraTip(e, html) { tip.innerHTML = html; tip.hidden = false; const w = tip.offsetWidth, h = tip.offsetHeight; let x = e.clientX + 14, y = e.clientY - h - 10; if (x + w > innerWidth - 8) x = e.clientX - w - 14; if (y < 8) y = e.clientY + 16; tip.style.left = x + 'px'; tip.style.top = y + 'px'; }
document.addEventListener('pointermove', e => { const t = e.target.closest && e.target.closest('[data-tip]'); if (t) muestraTip(e, t.dataset.tip); else tip.hidden = true; });
const tipTxt = (t, r) => `<b>${esc(t)}</b><br>${fmt(r[0])} publicaciones<br>${fmt(r[1])} convocatorias de empleo<br>${fmt(r[2])} plazas (donde consta)`;

function barras(m, k, labf, opt = {}) {
  const filas = orden(m).filter(([v]) => opt.incluirNC || v !== NC).slice(0, opt.max || 12);
  if (!filas.length) return '<p class="nota">Sin datos con estos filtros.</p>';
  const max = Math.max(...filas.map(f => f[1][MI[metrica]])) || 1;
  const sel = new Set(F.sel[k] || []);
  return `<div class="barras">${filas.map(([v, r]) => { const x = r[MI[metrica]];
    return `<button type="button" class="br ${sel.has(String(v)) ? 'sel' : ''}" data-fk="${k}" data-fv="${esc(v)}" data-tip="${esc(tipTxt(labf(v), r))}"><span class="t">${esc(labf(v))}</span><span class="b"><i style="width:${(100 * x / max).toFixed(1)}%"></i></span><span class="v">${fmt(x)}</span></button>`; }).join('')}</div>`;
}
function serie(el, A) {
  const meses = []; for (let a = F.desde; a <= F.hasta; a++) for (let m = 0; m < 12; m++) { if (a === D.maxA && m > +D.ultima.slice(5, 7) - 1) break; meses.push(a * 100 + m); }
  const draw = () => {
    const W = el.clientWidth, H = el.clientHeight; if (!W) return;
    const ml = 48, mr = 8, mt = 12, mb = 26, iw = W - ml - mr, ih = H - mt - mb;
    const vals = meses.map(k => (A.mesAnyo.get(k) || [0, 0, 0])[MI[metrica]]);
    const max = Math.max(1, ...vals); const paso = Math.pow(10, Math.floor(Math.log10(max))); const top = Math.ceil(max / paso) * paso;
    const bw = iw / meses.length, gap = bw > 6 ? 2 : bw > 3 ? 1 : 0, rr = Math.min(3, (bw - gap) / 2);
    let s = '';
    for (let t = 0; t <= 4; t++) { const y = mt + ih - ih * t / 4; s += `<line x1="${ml}" x2="${W - mr}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="${ml - 6}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--ink2)">${fmt(top * t / 4)}</text>`; }
    meses.forEach((k, j) => {
      const v = vals[j], h = ih * v / top, x = ml + j * bw, y = mt + ih - h, a = Math.floor(k / 100), m = k % 100;
      const r = A.mesAnyo.get(k) || [0, 0, 0];
      s += `<rect x="${x}" y="${mt}" width="${bw}" height="${ih}" fill="transparent" data-tip="${esc(tipTxt(MESES_L[m] + ' ' + a, r))}"/>`;
      if (h > 0) { const r2 = Math.min(rr, h); s += `<path d="M${x + gap / 2} ${mt + ih} V${y + r2} q0 -${r2} ${r2} -${r2} H${x + bw - gap / 2 - r2} q${r2} 0 ${r2} ${r2} V${mt + ih}Z" fill="var(--azul)" pointer-events="none"/>`; }
      if (m === 0) s += `<line x1="${x}" x2="${x}" y1="${mt}" y2="${mt + ih + 6}" stroke="var(--line)"/><text x="${x + 3}" y="${H - 8}" font-size="12" fill="var(--ink2)">${W < 520 ? "'" + String(a).slice(2) : a}</text>`;
    });
    s += `<line x1="${ml}" x2="${W - mr}" y1="${mt + ih}" y2="${mt + ih}" stroke="var(--ink2)"/>`;
    el.querySelector('svg').innerHTML = s;
  };
  if (el._ro) el._ro.disconnect(); const ro = new ResizeObserver(draw); ro.observe(el); el._ro = ro; draw();
}
function selMetrica() { return `<div class="seg" role="group" aria-label="Medir por">${Object.entries({conv: 'Convocatorias', plazas: 'Plazas', pub: 'Publicaciones'}).map(([k, t]) => `<button type="button" data-m="${k}" class="${metrica === k ? 'on' : ''}">${t}</button>`).join('')}</div>`; }

// ---------- vistas ----------
function titular(A) {
  if (!A.n) return 'No hay publicaciones con estos filtros.';
  const fam = orden(A.by.familia, 'conv').find(([v]) => v !== ''), cc = orden(A.by.ccaa, 'conv').find(([v]) => v !== NC && v !== 'EST');
  const ia = interanual(R.idx); let t = `${fmt(A.conv)} convocatorias de empleo público`;
  if (ia) { const d = delta(ia.r[ia.ult][1], ia.r[ia.ant][1]); if (d != null) t += `; en ${ia.ult} ${d >= 0 ? 'suben' : 'bajan'} un ${Math.abs(d).toFixed(0)} % frente a ${ia.ant}${ia.parcial ? ' (mismo periodo)' : ''}`; }
  if (fam && A.conv) t += `. Lo más convocado: ${lab('familia', fam[0]).toLowerCase()}`;
  if (cc && !(F.sel.ccaa || []).length) t += `; más actividad en ${ccaaNom(cc[0])}`;
  return t + '.';
}
function kpis(A) {
  const ia = interanual(R.idx);
  const d = j => { if (!ia) return ''; const x = delta(ia.r[ia.ult][j], ia.r[ia.ant][j]); if (x == null) return ''; return `<div class="d ${x >= 0 ? 'up' : 'down'}">${txtDelta(x)} en ${ia.ult} vs ${ia.ant}${ia.parcial ? '*' : ''}</div>`; };
  return `<div class="kpis">
    <div class="kpi"><div class="n">${fmt(A.conv)}</div><div class="l">convocatorias de empleo</div>${d(1)}</div>
    <div class="kpi"><div class="n">${fmt(A.plazas)}</div><div class="l">plazas convocadas (donde consta, ${pct(A.convConPlazas, A.conv)})</div>${d(2)}</div>
    <div class="kpi"><div class="n">${fmt(A.entM.size)}</div><div class="l">entidades que publican</div></div>
    <div class="kpi"><div class="n">${pct(A.temp, A.conv)}</div><div class="l">temporales, interinas o bolsas</div></div>
    <div class="kpi"><div class="n">${fmt(A.n)}</div><div class="l">publicaciones</div>${d(0)}</div>
  </div>${ia && ia.parcial ? `<p class="nota">* ${ia.ult} va hasta el ${+D.ultima.slice(8)} de ${MESES_L[+D.ultima.slice(5, 7) - 1]}; se compara con el mismo periodo de ${ia.ant}. Las fuentes con huecos en algún año (ver Cobertura) alteran la comparación.</p>` : ''}`;
}
function catTip(j) { const c = CAT[j - 1]; return `<b>${esc(c[1])}</b>${c[2] ? `<br>Dentro de: ${esc(CAT[c[2] - 1][1])}` : ''}<br>Grupo: ${esc(c[4] || '–')}<br>Titulación: ${esc(c[5] || '–')}<br>Personal: ${esc(c[6] || '–')}${c[8] ? `<br>CNO: ${esc(c[8])}` : ''}`; }
function tablaCatalogo(A, n = 20) {
  const f = orden(A.catp, 'conv').slice(0, n);
  if (!f.length) return '';
  return `<div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table stack"><thead><tr><th>Puesto</th><th>Grupo</th><th class="n">Convocatorias</th><th class="n">Plazas (donde consta)</th></tr></thead><tbody>${f.map(([j, r]) => `<tr class="clic" data-fk="puesto" data-fv="${esc(CAT[j - 1][0])}" data-tip="${esc(catTip(j))}"><td>${esc(CAT[j - 1][1])}${CAT[j - 1][2] ? `<br><small class="nota">${esc(CAT[CAT[j - 1][2] - 1][1])}</small>` : ''}</td><td>${esc(CAT[j - 1][4])}</td><td class="n">${fmt(r[1])}</td><td class="n">${fmt(r[2])}</td></tr>`).join('')}</tbody></table></div></div>`;
}
function tablaPuestos(A, n = 15) {
  const f = orden(A.puesto, 'conv').slice(0, n);
  if (!f.length) return '<p class="nota">Sin puestos identificados.</p>';
  return `<div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table stack"><thead><tr><th>Puesto</th><th class="n">Convocatorias</th><th class="n">Plazas (donde consta)</th></tr></thead><tbody>${f.map(([v, r]) => `<tr class="clic" data-q="${esc(M.puestos[v])}"><td>${esc(M.puestos[v])}</td><td class="n">${fmt(r[1])}</td><td class="n">${fmt(r[2])}</td></tr>`).join('')}</tbody></table></div></div>`;
}
function tablaEnt(A, n = 15) {
  const f = orden(A.entM).slice(0, n);
  return `<div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table stack"><thead><tr><th>Entidad</th><th>Tipo</th><th class="n">Convocatorias</th><th class="n">Plazas</th><th class="n">Publicaciones</th></tr></thead><tbody>${f.map(([k, r]) => `<tr class="clic" data-ent="${k}"><td>${esc(E[k][1])}<br><small class="nota">${esc(lugarEnt(E[k]))}</small></td><td>${esc(lab('tipo', M.dic.tipo[E[k][2]]))}</td><td class="n">${fmt(r[1])}</td><td class="n">${fmt(r[2])}</td><td class="n">${fmt(r[0])}</td></tr>`).join('')}</tbody></table></div></div>`;
}
function mesesBar(A) {
  const j = MI[metrica], max = Math.max(1, ...A.mes.map(r => r[j]));
  return `<div class="barras">${A.mes.map((r, m) => `<div class="br" data-tip="${esc(tipTxt(MESES_L[m], r))}"><span class="t">${MESES_L[m]}</span><span class="b"><i style="width:${(100 * r[j] / max).toFixed(1)}%"></i></span><span class="v">${fmt(r[j])}</span></div>`).join('')}</div><p class="nota">Suma de todos los años del filtro.</p>`;
}
function vPanel() {
  const A = agregar(R.idx); const el = $('#v-panel');
  const terr = (F.sel.ccaa || []).length === 1 ? {m: A.by.prov, k: 'prov', t: 'Por provincia', lab: provNom} : {m: A.by.ccaa, k: 'ccaa', t: 'Por comunidad autónoma', lab: ccaaNom};
  el.innerHTML = `<p class="titular">${esc(titular(A))}</p>${kpis(A)}
  <div class="bloque serie-card"><div class="cab-graf"><h3>Evolución mensual: ${MNOM[metrica]}</h3>${selMetrica()}</div>
  <div class="fig" id="g-serie" style="min-height:260px"><svg role="img" aria-label="Evolución mensual"></svg></div>
  <p class="nota">Pasa el cursor por cada mes para ver el detalle. Pulsa cualquier barra de abajo para filtrar.${metrica === 'plazas' ? ' El número de plazas solo consta en el BOE y en CIDO (Cataluña).' : ''}</p></div>
  <div class="rejilla">
    <div class="bloque"><h2>${terr.t}</h2>${barras(terr.m, terr.k, terr.lab, {max: 20})}</div>
    <div class="bloque"><h2>Familia profesional</h2>${barras(A.by.familia, 'familia', v => lab('familia', v), {max: 15, incluirNC: true})}<p class="nota">Clasificación automática por palabras clave del puesto.</p></div>
    <div class="bloque"><h2>Fijo o temporal</h2>${barras(A.by.duracion, 'duracion', v => lab('duracion', v), {incluirNC: true})}
      <h2>Fuente</h2>${barras(A.by.fuente, 'fuente', fuenteNom, {max: 21})}</div>
    <div class="bloque"><h2>Tipo de entidad</h2>${barras(A.by.tipo, 'tipo', v => lab('tipo', v), {max: 14})}</div>
    <div class="bloque"><h2>Sistema de acceso</h2>${barras(A.by.sistema, 'sistema', v => lab('sistema', v), {incluirNC: true})}
      <h2>Tipo de personal</h2>${barras(A.by.personal, 'personal', v => lab('personal', v), {incluirNC: true})}</div>
    <div class="bloque"><h2>Grupo / subgrupo</h2>${barras(A.by.grupo, 'grupo', v => lab('grupo', v), {incluirNC: true, max: 9})}
      <h2>Turno</h2>${barras(A.by.turno, 'turno', v => lab('turno', v), {incluirNC: true})}</div>
    <div class="bloque"><h2>Tipo de publicación</h2>${barras(A.by.acto, 'acto', v => lab('acto', v), {incluirNC: true})}
      <h2>Proceso</h2>${barras(A.by.proceso, 'proceso', v => lab('proceso', v), {incluirNC: true})}</div>
    <div class="bloque"><h2>Época del año</h2>${mesesBar(A)}</div>
  </div>
  ${CAT.length ? `<h2>Puestos más convocados</h2><p class="nota">Según el catálogo de puestos (cuerpos, escalas y categorías). Pulsa un puesto para filtrar; pasa el cursor para ver grupo y titulación.</p>${tablaCatalogo(A)}<h2>Denominaciones más frecuentes</h2><p class="nota">Tal como aparecen en las convocatorias. Pulsa una para buscarla.</p>` : '<h2>Puestos más convocados</h2><p class="nota">Pulsa un puesto para buscarlo.</p>'}${tablaPuestos(A)}
  <h2>Entidades que más convocan</h2>${tablaEnt(A)}`;
  serie($('#g-serie'), A);
}

let turnoPub = 0;
// plazo de solicitud de una fila: {ini, fin, estado} o null
function plazoDe(i) {
  if (!C.pfin || !C.pfin[i]) return null;
  const ini = C.dia[i] + C.pini[i], fin = C.pfin[i];
  return {ini, fin, estado: HOY < ini ? 'proximo' : HOY <= fin ? 'abierto' : 'cerrado'};
}
const ESTADO_PL = {abierto: 'Plazo abierto', proximo: 'Plazo aún no abierto', cerrado: 'Plazo cerrado'};
function plazoHtml(i, corto) {
  const p = plazoDe(i); if (!p) return '';
  const quedan = p.fin - HOY;
  return `<span class="plazo ${p.estado}" title="Plazo de solicitud estimado a partir de la duración que indica el BOE (${esc(isoDia(p.ini))} a ${esc(isoDia(p.fin))}); no tiene en cuenta festivos autonómicos ni locales.">${ESTADO_PL[p.estado]}${p.estado === 'abierto' ? ` · ${quedan ? `quedan ${quedan} días` : 'termina hoy'}` : ''}${corto ? '' : `<br><small>${fechaTxt(isoDia(p.ini))} – ${fechaTxt(isoDia(p.fin))} (aprox.)</small>`}</span>`;
}
const ORDENES = {reciente: 'Más recientes primero', antigua: 'Más antiguas primero', plazo: 'Plazos abiertos, por fecha de cierre'};
function ordenarPub(idx) {
  if (ordenPub === 'antigua') return idx;
  if (ordenPub === 'reciente') { const out = new Uint32Array(idx.length); for (let j = 0; j < idx.length; j++) out[j] = idx[idx.length - 1 - j]; return out; }
  // plazo: primero los abiertos (cierre más próximo), luego los que aún no se han abierto, luego el resto por fecha descendente
  const ab = [], pr = [], resto = [];
  for (let j = idx.length - 1; j >= 0; j--) { const i = idx[j], p = plazoDe(i); if (p && p.estado === 'abierto') ab.push(i); else if (p && p.estado === 'proximo') pr.push(i); else resto.push(i); }
  ab.sort((a, b) => C.pfin[a] - C.pfin[b]); pr.sort((a, b) => C.pfin[a] - C.pfin[b]);
  return Uint32Array.from([...ab, ...pr, ...resto]);
}
async function vPublicaciones() {
  const el = $('#v-publicaciones'), tam = 50, mio = ++turnoPub;
  const idx = ordenarPub(R.idx), tot = idx.length, pags = Math.max(1, Math.ceil(tot / tam)); pagPub = Math.min(pagPub, pags - 1);
  const vis = Array.from(idx.subarray(pagPub * tam, pagPub * tam + tam));
  let abiertos = 0; for (let j = 0; j < R.idx.length; j++) { const p = plazoDe(R.idx[j]); if (p && p.estado === 'abierto') abiertos++; }
  const fila = i => { const e = C.ent[i] !== 65535 ? E[C.ent[i]] : null, x = textoFila(i), u = urlFila(x);
    return `<tr><td class="n">${fechaTxt(fechaDe(i))}</td><td>${e ? `<a href="#publicaciones" data-ent="${C.ent[i]}">${esc(e[1])}</a>` : '<span class="nota">Sin entidad</span>'}</td><td>${esc(lab('acto', M.dic.tipo_acto[C.acto[i]]))}<br><small class="nota">${esc(fuenteNom(M.dic.boletin[C.boletin[i]]))}${C.dup[i] ? ' · extracto repetido' : ''}${M.dic.duracion[C.duracion[i]] === 'temporal' ? ' · temporal' : ''}</small>${C.anex && C.anex[i] ? '<br><span class="tag badge t-examen">Anuncia fecha de examen</span>' : ''}</td><td>${x ? esc(x[0]) : '<span class="nota">…</span>'}${C.catpuesto && C.catpuesto[i] ? `<br><small class="nota">${esc(CAT[C.catpuesto[i] - 1][1])}</small>` : C.puesto[i] ? `<br><small class="nota">${esc(M.puestos[C.puesto[i]])}</small>` : ''}${exHtml(i)}</td><td>${plazoHtml(i)}</td><td class="n">${C.plazas[i] === 65535 ? '' : C.plazas[i]}</td><td>${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">Ver</a>` : ''}${conDocs(i) ? `<br><button class="btn-txt" type="button" data-conv="${i}">Documentos</button>` : ''}${conCrono(i) ? `<br><button class="btn-txt" type="button" data-crono="${i}">Cronología</button>` : ''}</td></tr>`; };
  // separadores por mes (en orden por fecha)
  const filas = () => { let prev = -1, out = ''; for (const i of vis) { const dd = C.dia[i], k = D.dAnyo[dd] * 100 + D.dMes[dd];
    if (ordenPub !== 'plazo' && k !== prev) { out += `<tr class="sep-mes"><td colspan="7">${MESES_L[k % 100][0].toUpperCase() + MESES_L[k % 100].slice(1)} de ${Math.floor(k / 100)}</td></tr>`; prev = k; } out += fila(i); } return out; };
  const pinta = () => { el.innerHTML = `<p class="titular">${fmt(tot)} publicaciones con estos filtros${abiertos ? ` · <a href="#publicaciones" data-orden="plazo">${fmt(abiertos)} con el plazo de solicitud abierto</a>` : ''}</p>
  <div class="acciones"><label class="ordena"><span>Ordenar</span> <select class="form-select" id="orden-pub">${Object.entries(ORDENES).map(([k, t]) => `<option value="${k}" ${k === ordenPub ? 'selected' : ''}>${t}</option>`).join('')}</select></label><button class="btn" data-acc="csv" type="button">Descargar CSV</button><button class="btn" data-acc="copiacsv" type="button">Copiar CSV</button></div>
  <div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table stack"><thead><tr><th>Fecha</th><th>Entidad</th><th>Publicación</th><th>Texto / puesto</th><th>Plazo de solicitud</th><th class="n">Plazas</th><th>Enlace</th></tr></thead><tbody>${filas()}</tbody></table></div></div>
  <div class="pag"><button class="btn" data-pag="-1" ${pagPub ? '' : 'disabled'} type="button">Anteriores</button><span>Página ${pagPub + 1} de ${fmt(pags)}</span><button class="btn" data-pag="1" ${pagPub < pags - 1 ? '' : 'disabled'} type="button">Siguientes</button></div>
  <p class="nota">El plazo de solicitud se calcula con la duración que indica el BOE («veinte días hábiles»…) desde el día siguiente a la publicación, sin festivos autonómicos ni locales: confírmalo en las bases. Solo consta en el BOE.</p>`; };
  pinta();
  const pend = [];
  if (vis.some(i => !textoFila(i))) pend.push(cargarTextos(vis));
  if (!EX) pend.push(examenes());
  if (pend.length) { await Promise.all(pend); if (mio === turnoPub && vista === 'publicaciones') pinta(); }
}

function vEntidades() {
  const el = $('#v-entidades');
  const S = {ccaa: new Set(F.sel.ccaa || []), prov: new Set(F.sel.prov || []), ambito: new Set(F.sel.ambito || []), tipo: new Set(F.sel.tipo || [])};
  const enR = new Map(); for (let j = 0; j < R.idx.length; j++) { const e = C.ent[R.idx[j]]; if (e !== 65535) enR.set(e, (enR.get(e) || 0) + 1); }
  const qn = norm(qEnt).trim(), q = qn.split(/\s+/).filter(Boolean);
  const out = [], sc = new Float32Array(NE);
  for (let i = 0; i < NE; i++) {
    const e = E[i];
    if (S.ccaa.size && !S.ccaa.has(e[4] || 'EST')) continue;
    if (S.prov.size && !S.prov.has(e[5] || NC)) continue;
    if (S.ambito.size && !S.ambito.has(M.dic.ambito[e[3]])) continue;
    if (S.tipo.size && !S.tipo.has(M.dic.tipo[e[2]])) continue;
    if (soloConPub && !enR.has(i)) continue;
    if (q.length && !(sc[i] = puntuaEnt(i, qn, q))) continue;
    out.push(i);
  }
  out.sort((a, b) => sc[b] - sc[a] || (enR.get(b) || 0) - (enR.get(a) || 0) || E[a][1].localeCompare(E[b][1], 'es'));
  const tam = 50, pags = Math.max(1, Math.ceil(out.length / tam)); pagEnt = Math.min(pagEnt, pags - 1);
  const foco = document.activeElement && document.activeElement.id === 'qe';
  el.innerHTML = `<p class="titular">${fmt(out.length)} entidades${soloConPub ? ' con publicaciones que cumplen los filtros' : ' del inventario con estos filtros de territorio y tipo'}</p>
  <div class="anyos" style="max-width:640px"><label><span>Buscar entidad o municipio</span><input id="qe" class="form-control" type="search" value="${esc(qEnt)}" placeholder="Nombre de la entidad"></label>
  <label class="op" style="align-self:end"><input class="form-check-input" type="checkbox" id="solo" ${soloConPub ? 'checked' : ''}><b>Solo con publicaciones</b></label></div>
  <div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table stack"><thead><tr><th>Entidad</th><th>Tipo</th><th>Lugar</th><th class="n">Publicaciones (filtro)</th><th class="n">Total 2021–hoy</th></tr></thead><tbody>
  ${out.slice(pagEnt * tam, pagEnt * tam + tam).map(i => { const e = E[i]; const a = qEnt ? aliasDeEnt(i, qEnt) : null; return `<tr class="clic" data-ent="${i}"><td>${esc(e[1])}${a ? `<br><small class="nota">${a.o === 'organo' ? 'Incluye el órgano' : 'También'}: ${esc(a.n)}</small>` : ''}</td><td>${esc(lab('tipo', M.dic.tipo[e[2]]))}</td><td>${esc(lugarEnt(e))}</td><td class="n">${fmt(enR.get(i) || 0)}</td><td class="n">${fmt(e[10])}</td></tr>`; }).join('')}
  </tbody></table></div></div>
  <div class="pag"><button class="btn" data-pe="-1" ${pagEnt ? '' : 'disabled'} type="button">Anteriores</button><span>Página ${pagEnt + 1} de ${fmt(pags)}</span><button class="btn" data-pe="1" ${pagEnt < pags - 1 ? '' : 'disabled'} type="button">Siguientes</button></div>
  <p class="nota">Los filtros de comunidad, provincia, ámbito y tipo de entidad se aplican al inventario completo. Desmarca «Solo con publicaciones» para ver también las entidades sin publicaciones recogidas.</p>`;
  if (foco) { const i = $('#qe'); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
}

function vCobertura() {
  const fu = Object.entries(M.fuentes).sort((a, b) => b[1][0] - a[1][0]);
  const tot = fu.reduce((s, [, x]) => s + x[0], 0), totE = fu.reduce((s, [, x]) => s + x[1], 0), totP = fu.reduce((s, [, x]) => s + x[2], 0), totD = fu.reduce((s, [, x]) => s + x[3], 0);
  let fam = 0, dur = 0; const iT = M.dic.duracion.indexOf(''); for (let i = 0; i < N; i++) { if (C.familia[i]) fam++; if (C.duracion[i] !== iT) dur++; }
  const c = M.cobertura.filter(r => r.ambito !== 'TOTAL' && +r.entidades >= 20).sort((a, b) => b.entidades - a.entidades);
  $('#v-cobertura').innerHTML = `<p class="titular">Qué cubren estos datos y qué no</p>
  <div class="kpis"><div class="kpi"><div class="n">${fmt(tot)}</div><div class="l">publicaciones de ${fu.length} fuentes</div></div>
  <div class="kpi"><div class="n">${pct(totE, tot)}</div><div class="l">asignadas a una entidad</div></div>
  <div class="kpi"><div class="n">${pct(totP, tot)}</div><div class="l">con número de plazas</div></div>
  <div class="kpi"><div class="n">${pct(fam, N)}</div><div class="l">con familia profesional</div></div>
  <div class="kpi"><div class="n">${pct(dur, N)}</div><div class="l">con fijo o temporal identificado</div></div></div>
  <div class="aviso-cob"><b>Faltan fuentes.</b> No hay datos de los diarios de Murcia, País Vasco, Asturias, Cantabria y Ceuta, ni de la mayoría de los boletines provinciales (solo Badajoz, Córdoba, Granada desde 2024, A Coruña y Gipuzkoa hasta 2022, y los de Cataluña a través de CIDO; en Madrid, Baleares, Navarra y La Rioja el diario autonómico hace de boletín provincial). Algunas fuentes tienen años incompletos (ver tabla). Las webs propias solo cubren unas 730 entidades desde mayo de 2026. Por eso las comparaciones entre territorios reflejan también qué fuentes hay.</div>
  <h2>Por fuente</h2>
  <div class="scroll"><div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table"><thead><tr><th>Fuente</th><th class="n">Publicaciones</th><th class="n">Con entidad</th><th class="n">Con nº de plazas</th><th class="n">Extractos repetidos</th><th class="n">Desde</th><th class="n">Hasta</th></tr></thead><tbody>
  ${fu.map(([k, x]) => `<tr><td>${esc(fuenteNom(k))}${M.boletines[k] && M.boletines[k][1] !== fuenteNom(k) ? `<br><small class="nota">${esc(M.boletines[k][1])}</small>` : ''}</td><td class="n">${fmt(x[0])}</td><td class="n">${pct(x[1], x[0])}</td><td class="n">${pct(x[2], x[0])}</td><td class="n">${x[3] ? fmt(x[3]) : ''}</td><td class="n">${fechaTxt(x[4])}</td><td class="n">${fechaTxt(x[5])}</td></tr>`).join('')}
  <tr><td><b>Total</b></td><td class="n"><b>${fmt(tot)}</b></td><td class="n">${pct(totE, tot)}</td><td class="n">${pct(totP, tot)}</td><td class="n">${fmt(totD)}</td><td></td><td></td></tr></tbody></table></div></div></div>
  <ul><li><b>Convocatoria de empleo</b>: publicación de tipo convocatoria que no es provisión de puestos (concursos de traslados y libres designaciones son movilidad interna). Incluye procesos de ingreso fijos y temporales, bolsas e interinidades.</li>
  <li><b>Extractos repetidos</b>: las entidades locales publican las bases en su boletín y luego un extracto en el BOE. Cuando tenemos ese boletín y una convocatoria de la misma entidad en los 18 meses anteriores, el extracto del BOE se marca y, por defecto, no se cuenta dos veces (casilla «Contar cada convocatoria una vez»).</li>
  <li><b>Fechas</b>: cada publicación lleva su fecha en el boletín. El plazo de solicitud (solo BOE) se estima con la duración que indica («veinte días hábiles»…) desde el día siguiente a la publicación, sin sábados, domingos ni festivos nacionales; no descuenta festivos autonómicos ni locales. Las fechas de examen se leen del texto de los anuncios del BOE (listas de admitidos, tribunales…); en el resto de boletines se marca el anuncio que dice la fecha, pero la fecha concreta hay que verla en él.</li>
  <li><b>Plazas</b>: el número solo consta en el BOE y en CIDO; en el resto de diarios no se ha extraído aún.</li>
  <li><b>Fijo o temporal, familia profesional y puesto</b>: deducidos del texto por palabras clave (castellano, catalán y gallego); revisa los casos dudosos en el enlace.</li>
  <li><b>Webs de las entidades</b>: la fecha puede ser la del día en que se vio la oferta por primera vez.</li>
  <li><b>Territorio</b>: el de la entidad convocante. Ministerios y organismos estatales aparecen como «ámbito estatal».</li>
  <li><b>Actualización</b>: datos de ${esc(M.generado)}; última publicación, ${esc(fechaTxt(D.ultima))}.</li></ul>
  <h2>Entidades del inventario</h2><p class="nota">Tipos con 20 entidades o más.</p>
  <div class="scroll"><div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table"><thead><tr><th>Ámbito</th><th>Tipo</th><th class="n">Entidades</th><th class="n">Con web</th><th class="n">Con logo</th></tr></thead><tbody>
  ${c.map(r => `<tr><td>${esc(lab('ambito', r.ambito))}</td><td>${esc(lab('tipo', r.tipo))}</td><td class="n">${fmt(r.entidades)}</td><td class="n">${fmt(r.con_web)}</td><td class="n">${fmt(r.con_logo)}</td></tr>`).join('')}</tbody></table></div></div></div>
  <h2>Documentos de las convocatorias</h2><div id="cob-docs"><p class="nota">Cargando…</p></div>
  <h2>Fuentes</h2><p>Inventario: DIR3, INVENTE (Ministerio de Hacienda) e INE. Publicaciones: BOE (datos abiertos), diarios autonómicos, boletines provinciales, CIDO (Diputació de Barcelona) y webs de empleo de las entidades. Fichas: Wikidata (CC0), Wikipedia (CC BY-SA 4.0) y Wikimedia Commons. Documentos de las convocatorias: texto de cada convocatoria en el BOE y webs oficiales de los convocantes (solo enlaces).</p>`;
  cobDocs();
}

// ---------- informe ----------
function filasPor(m, labf, n, tot) { return orden(m, 'conv').filter(([, r]) => r[0]).slice(0, n).map(([v, r]) => [labf(v), r[1], r[2], r[0], pct(r[1], tot)]); }
function tablaInf(cab, filas) { return `<div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table stack"><thead><tr>${cab.map((c, j) => `<th class="${j ? 'n' : ''}">${c}</th>`).join('')}</tr></thead><tbody>${filas.map(f => `<tr>${f.map((x, j) => `<td class="${j ? 'n' : ''}">${typeof x === 'number' ? fmt(x) : esc(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`; }
function md(cab, filas) { return `| ${cab.join(' | ')} |\n|${cab.map((c, j) => j ? '---:' : '---').join('|')}|\n` + filas.map(f => `| ${f.map(x => typeof x === 'number' ? fmt(x) : String(x).replace(/\|/g, '/')).join(' | ')} |`).join('\n'); }
function construirInforme() {
  const A = agregar(R.idx), filtros = descFiltros().map(c => c.t), ia = interanual(R.idx);
  const hoy = new Date(), hoyT = `${hoy.getDate()} de ${MESES_L[hoy.getMonth()]} de ${hoy.getFullYear()}`;
  const secc = [];
  const terrUna = (F.sel.ccaa || []).length === 1 && !(F.sel.prov || []).length, provUna = (F.sel.prov || []).length === 1;
  const terr = provUna ? null : terrUna ? {t: 'provincia', m: A.by.prov, lab: provNom} : {t: 'comunidad autónoma', m: A.by.ccaa, lab: ccaaNom};
  const fam = orden(A.by.familia, 'conv').filter(([v]) => v !== '');
  const pue = orden(A.puesto, 'conv');
  const sis = orden(A.by.sistema, 'conv').filter(([v]) => v !== NC);
  const mesPico = A.mes.map((r, m) => [m, r[1]]).sort((a, b) => b[1] - a[1]).slice(0, 3).map(x => MESES_L[x[0]]);
  const ent = orden(A.entM, 'conv');
  const nEnt = ent.filter(([, r]) => r[1]).length;
  const fuentes = orden(A.by.fuente, 'pub').map(([v]) => fuenteNom(v));
  const res = [];
  res.push(`Entre ${F.desde} y ${F.hasta}${F.hasta === D.maxA ? ` (hasta el ${fechaTxt(D.ultima)})` : ''} se han recogido ${fmt(A.conv)} convocatorias de empleo público de ${fmt(nEnt)} entidades, en ${fuentes.length} fuentes (${fuentes.slice(0, 5).join(', ')}${fuentes.length > 5 ? '…' : ''}).`);
  if (A.plazas) res.push(`Suman ${fmt(A.plazas)} plazas en las convocatorias donde consta el número (${pct(A.convConPlazas, A.conv)} del total).`);
  if (ia) { const d = delta(ia.r[ia.ult][1], ia.r[ia.ant][1]); if (d != null) res.push(`En ${ia.ult} las convocatorias ${d >= 0 ? 'crecen' : 'caen'} un ${Math.abs(d).toFixed(0)} % respecto a ${ia.ant}${ia.parcial ? ', comparando el mismo periodo del año' : ''}.`); }
  if (A.conv) res.push(`El ${pct(A.temp, A.conv)} son temporales, interinidades o bolsas, y el ${pct(A.estab, A.conv)} procesos de estabilización.`);
  if (terr) { const t = orden(terr.m, 'conv').filter(([v]) => v !== NC && v !== 'EST')[0]; if (t && A.conv) res.push(`La ${terr.t} con más convocatorias es ${terr.lab(t[0])} (${pct(t[1][1], A.conv)} del total).`); }
  if (fam[0] && A.conv) res.push(`Familia profesional más convocada: ${lab('familia', fam[0][0]).toLowerCase()} (${pct(fam[0][1][1], A.conv)})${fam[1] ? `, seguida de ${lab('familia', fam[1][0]).toLowerCase()}` : ''}.`);
  const cp = orden(A.catp, 'conv');
  if (cp[0]) res.push(`Puestos más convocados: ${cp.slice(0, 4).map(([j, r]) => `${CAT[j - 1][1].toLowerCase()} (${fmt(r[1])})`).join(', ')}.`);
  else if (pue[0]) res.push(`Puestos más convocados: ${pue.slice(0, 4).map(([v, r]) => `${M.puestos[v].toLowerCase()} (${fmt(r[1])})`).join(', ')}.`);
  if (sis[0] && A.conv) res.push(`Sistema de acceso más habitual: ${lab('sistema', sis[0][0]).toLowerCase()} (${pct(sis[0][1][1], A.conv)} de las convocatorias).`);
  if (A.conv) res.push(`Los meses con más convocatorias son ${mesPico.join(', ')}.`);
  secc.push({t: 'Resumen', html: `<ul>${res.map(r => `<li>${esc(r)}</li>`).join('')}</ul>`, md: res.map(r => '- ' + r).join('\n')});
  const anyos = []; for (let a = F.desde; a <= F.hasta; a++) { const r = A.anyo.get(a) || [0, 0, 0]; anyos.push([String(a) + (a === D.maxA && D.ultima.slice(5) !== '12-31' ? '*' : ''), r[1], r[2], r[0]]); }
  const cabA = ['Año', 'Convocatorias', 'Plazas (donde consta)', 'Publicaciones'], maxA = Math.max(1, ...anyos.map(a => a[1]));
  secc.push({t: 'Evolución anual', html: `<div class="barras">${anyos.map(a => `<div class="br"><span class="t">${a[0]}</span><span class="b"><i style="width:${(100 * a[1] / maxA).toFixed(1)}%"></i></span><span class="v">${fmt(a[1])}</span></div>`).join('')}</div>${tablaInf(cabA, anyos)}${anyos.some(a => a[0].endsWith('*')) ? '<p class="nota">* Año en curso.</p>' : ''}`, md: md(cabA, anyos)});
  const cab5 = t => [t, 'Convocatorias', 'Plazas', 'Publicaciones', '% convocatorias'];
  if (terr) { const cab = cab5(terr.t[0].toUpperCase() + terr.t.slice(1)), f = filasPor(terr.m, terr.lab, 25, A.conv); secc.push({t: 'Dónde', html: tablaInf(cab, f), md: md(cab, f)}); }
  { const cab = cab5('Tipo de entidad'), f = filasPor(A.by.tipo, v => lab('tipo', v), 15, A.conv), cab2 = ['Entidad', 'Convocatorias', 'Plazas', 'Publicaciones'], f2 = ent.slice(0, 20).map(([k, r]) => [E[k][1] + (lugarEnt(E[k]) ? ` (${lugarEnt(E[k])})` : ''), r[1], r[2], r[0]]);
    secc.push({t: 'Quién convoca', html: tablaInf(cab, f) + '<h3 style="margin-top:18px">Entidades con más convocatorias</h3>' + tablaInf(cab2, f2), md: md(cab, f) + '\n\n' + md(cab2, f2)}); }
  { const cab = cab5('Familia profesional'), f = filasPor(A.by.familia, v => lab('familia', v), 20, A.conv), cab2 = ['Puesto', 'Convocatorias', 'Plazas'], f2 = pue.slice(0, 25).map(([v, r]) => [M.puestos[v], r[1], r[2]]);
    const cab3 = ['Puesto (catálogo)', 'Grupo', 'Convocatorias', 'Plazas'], f3 = orden(A.catp, 'conv').slice(0, 25).map(([j, r]) => [CAT[j - 1][1], CAT[j - 1][4] || '–', r[1], r[2]]);
    const h3 = f3.length ? '<h3 style="margin-top:18px">Puestos más convocados (catálogo)</h3>' + tablaInf(cab3, f3) : '';
    secc.push({t: 'Qué plazas', html: tablaInf(cab, f) + h3 + '<h3 style="margin-top:18px">Denominaciones más frecuentes</h3>' + tablaInf(cab2, f2), md: md(cab, f) + (f3.length ? '\n\n' + md(cab3, f3) : '') + '\n\n' + md(cab2, f2)}); }
  { const partes = [['Fijo o temporal', 'duracion'], ['Sistema de acceso', 'sistema'], ['Tipo de personal', 'personal'], ['Grupo / subgrupo', 'grupo'], ['Turno', 'turno'], ['Proceso', 'proceso']];
    let h = '', m = ''; for (const [t, k] of partes) { const cab = cab5(t), f = filasPor(A.by[k], v => FK[k].lab(v), 12, A.conv); h += `<h3 style="margin-top:14px">${t}</h3>` + tablaInf(cab, f); m += md(cab, f) + '\n\n'; }
    secc.push({t: 'Cómo se accede', html: h + '<p class="nota">Una convocatoria puede tener varios sistemas, turnos o grupos: los porcentajes pueden sumar más de 100.</p>', md: m}); }
  { const cab = ['Mes', 'Convocatorias', 'Plazas', 'Publicaciones'], f = A.mes.map((r, m) => [MESES_L[m], r[1], r[2], r[0]]); secc.push({t: 'Cuándo se convoca', html: tablaInf(cab, f), md: md(cab, f)}); }
  { const cab = ['Fuente', 'Publicaciones', 'Convocatorias'], f = orden(A.by.fuente, 'pub').map(([v, r]) => [fuenteNom(v), r[0], r[1]]); secc.push({t: 'Fuentes usadas', html: tablaInf(cab, f), md: md(cab, f)}); }
  const lim = `Fuentes: BOE, diarios autonómicos, boletines provinciales disponibles, CIDO y webs de entidades, ${F.desde}–${F.hasta}. Faltan los diarios de Murcia, País Vasco, Asturias, Cantabria y Ceuta y la mayoría de los BOP, y algunas fuentes tienen años incompletos: las diferencias entre territorios reflejan también la cobertura. ${F.unica ? 'Los extractos del BOE de convocatorias ya recogidas en su boletín no se cuentan dos veces. ' : ''}El número de plazas solo consta en el BOE y CIDO. Fijo o temporal, familia profesional y puesto se asignan automáticamente por palabras clave.`;
  secc.push({t: 'Cobertura y limitaciones', html: `<div class="aviso-cob">${esc(lim)}</div>`, md: lim});
  const titulo = 'Informe de empleabilidad en el sector público';
  const html = `<div class="portada"><h1>${titulo}</h1><p class="sub">${filtros.length ? 'Filtros: ' + esc(filtros.join(' · ')) : 'Toda España, todas las entidades y fuentes'}<br>Generado el ${hoyT} con datos hasta el ${esc(fechaTxt(D.ultima))}.</p></div>
    ${kpis(A)}${secc.map(s => `<h2>${s.t}</h2>${s.html}`).join('')}`;
  const mdTxt = `# ${titulo}\n\n${filtros.length ? 'Filtros: ' + filtros.join(' · ') : 'Toda España, todas las entidades y fuentes'}\n\nGenerado el ${hoyT} con datos hasta el ${D.ultima}.\n\n` + secc.map(s => `## ${s.t}\n\n${s.md}`).join('\n\n') + '\n';
  return {html, md: mdTxt};
}
let ultimoInforme = null;
function vInforme() {
  const I = construirInforme(); ultimoInforme = I;
  $('#v-informe').innerHTML = `<div class="acciones"><button class="btn btn-primary" data-acc="copiamd" type="button">Copiar informe</button><button class="btn" data-acc="md" type="button">Descargar (.md)</button><button class="btn" data-acc="imprimir" type="button">Imprimir o guardar PDF</button><button class="btn" data-acc="csv" type="button">Descargar datos (CSV)</button></div>
  <p class="nota">El informe usa todos los filtros de la izquierda. Cambia cualquier filtro y se rehace al momento.</p>
  <article class="informe">${I.html}</article>`;
}

// ---------- exportar ----------
const MAX_TROZOS_CSV = 16;
async function csvPubs() {
  const idx = R.idx, nT = new Set(); for (let j = 0; j < idx.length; j++) nT.add(Math.floor(idx[j] / M.trozo));
  const conTexto = nT.size <= MAX_TROZOS_CSV;
  if (conTexto) { aviso('Preparando el CSV…'); await cargarTextos(idx); }
  const cab = ['fecha', 'fuente', 'entidad_uid', 'entidad', 'tipo_entidad', 'ambito', 'comunidad', 'provincia', 'municipio', 'tipo_acto', 'proceso', 'n_plazas', 'puesto', 'puesto_catalogo', 'familia', 'fijo_temporal', 'sistema', 'turno', 'personal', 'grupos', 'estabilizacion', 'extracto_repetido', 'plazo_inicio_aprox', 'plazo_fin_aprox', 'anuncia_examen', ...(conTexto ? ['texto', 'url'] : [])];
  const q = v => { const s = String(v ?? ''); return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const d = M.dic, out = [cab.join(',')];
  for (let j = 0; j < idx.length; j++) {
    const i = idx[j], e = C.ent[i] !== 65535 ? E[C.ent[i]] : null, x = conTexto ? textoFila(i) : null;
    out.push([fechaDe(i), d.boletin[C.boletin[i]], e ? e[0] : '', e ? e[1] : '', e ? d.tipo[e[2]] : '', e ? d.ambito[e[3]] : '', e && e[4] ? M.ccaa[e[4]] : '', e && e[5] ? provNom(e[5]) : '', e && e[6] ? M.municipios[e[6]] || '' : '', d.tipo_acto[C.acto[i]], d.proceso[C.proceso[i]], C.plazas[i] === 65535 ? '' : C.plazas[i], M.puestos[C.puesto[i]], C.catpuesto && C.catpuesto[i] ? CAT[C.catpuesto[i] - 1][0] : '', d.familia[C.familia[i]], d.duracion[C.duracion[i]], d.sistema[C.sistema[i]], d.turno[C.turno[i]], d.personal[C.personal[i]], d.grupos[C.grupos[i]], C.estab[i] ? 'si' : 'no', C.dup[i] ? 'si' : 'no', plazoDe(i) ? isoDia(plazoDe(i).ini) : '', plazoDe(i) ? isoDia(plazoDe(i).fin) : '', C.anex && C.anex[i] ? 'si' : 'no', ...(conTexto ? [x ? x[0] : '', urlFila(x)] : [])].map(q).join(','));
  }
  if (!conTexto) aviso('Demasiadas filas para incluir texto y enlace: el CSV lleva solo los campos estructurados. Acota los filtros para incluirlos.');
  return out.join('\n');
}
function descargar(nombre, texto, tipo) {
  try { const b = new Blob(['﻿' + texto], {type: tipo}); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = nombre; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    setTimeout(() => aviso('Descarga iniciada. Si no aparece (vista previa con descargas bloqueadas), usa «Copiar».'), 300); } catch (e) { aviso('Este visor no permite descargas: usa «Copiar».'); }
}
async function copiar(t) {
  try { await navigator.clipboard.writeText(t); aviso('Copiado al portapapeles.'); }
  catch (e) { const ta = document.createElement('textarea'); ta.value = t; document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e2) {} ta.remove(); aviso(ok ? 'Copiado al portapapeles.' : 'No se pudo copiar en este visor.'); }
}
function nombreFich(ext) { const d = descFiltros().map(c => norm(c.t).replace(/[^a-z0-9]+/g, '-')).join('_').slice(0, 60); return `empleo-publico${d ? '_' + d : ''}.${ext}`; }

// ---------- ficha de entidad ----------
let cargandoFichas = null;
async function abrirFicha(i) {
  const dlg = $('#ficha'), e = E[i];
  const ini = e[1].replace(/^(Ayuntamiento|Ajuntament|Concello|Udala|Ministerio|Universidad|Universitat|Fundación|Consorcio|Mancomunidad) (de |d'|del |de la |da )?/i, '').trim().slice(0, 2).toUpperCase();
  const pubs = []; for (let j = 0; j < N; j++) if (C.ent[j] === i && !(F.unica && C.dup[j])) pubs.push(j);
  const A = agregar(pubs);
  const anyos = []; for (let a = D.minA; a <= D.maxA; a++) anyos.push([a, (A.anyo.get(a) || [0, 0, 0])]);
  const maxA = Math.max(1, ...anyos.map(a => a[1][1]));
  const padre = e[7] >= 0 ? E[e[7]] : null, hijos = D.hijos.get(i) || [];
  const ult = pubs.slice(-8).reverse();
  const ea = D.entAlias[i], tamb = [...new Set(ea.filter(x => x.o !== 'organo' && x.o !== 'incluye').map(x => x.n))].slice(0, 10), incl = ea.filter(x => x.o === 'incluye' && x.n === D.alias[x.j].n), orgs = ea.filter(x => x.o === 'organo');
  const fu = orden(A.by.fuente, 'pub').map(([v, r]) => `${fuenteNom(v)} (${fmt(r[0])})`).join(', ');
  const render = (fi) => {
    const lic = fi && fi[5] ? `<p class="nota">Logo: ${esc(fi[6] || 'autor en Commons')}, ${esc(fi[5])}${fi[7] ? ` · <a href="${esc(fi[7])}" target="_blank" rel="noopener">Wikimedia Commons</a>` : ''}</p>` : '';
    const can = fi ? fi[8].map(c => { const b = M.boletines[c[0]]; const nom = c[0] === 'web' ? 'Web / sede electrónica' : b ? b[1] : c[0]; const url = c[0] === 'web' ? c[3] : b ? b[2] : '';
      const base = c[1].includes('observado') ? `${fmt(c[2])} publicaciones observadas` : c[1] === 'norma' ? 'obligado por norma' : c[1] === 'wikidata' || c[1] === 'dominio_correo_dir3' ? 'web propia' : c[1];
      return `<li>${url && /^https?:/.test(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(nom)}</a>` : esc(nom)} <span class="tag badge">${esc(base)}</span></li>`; }).join('') : '';
    dlg.innerHTML = `<div class="in"><div class="cab"><div class="logo">${e[9] ? `<img src="${esc(e[9])}" alt="" referrerpolicy="no-referrer" onerror="this.replaceWith(document.createTextNode('${esc(ini)}'))">` : esc(ini)}</div>
      <div><h2 style="margin:0">${esc(e[1])}</h2><p class="sub">${esc(lab('tipo', M.dic.tipo[e[2]]))} · ${esc(lab('ambito', M.dic.ambito[e[3]]))}${lugarEnt(e) ? ' · ' + esc(lugarEnt(e)) : ''}</p></div>
      <button class="btn cerrar" type="button" data-cerrar>Cerrar</button></div>
      ${lic}
      <dl class="dl">${e[11] ? `<dt>NIF</dt><dd>${esc(e[11])}</dd>` : ''}${padre ? `<dt>Depende de</dt><dd><a href="#" data-ficha="${e[7]}">${esc(padre[1])}</a></dd>` : ''}
      ${hijos.length ? `<dt>Entidades dependientes</dt><dd>${fmt(hijos.length)}: ${hijos.slice().sort((a, b) => E[b][10] - E[a][10]).slice(0, 6).map(h => `<a href="#" data-ficha="${h}">${esc(E[h][1])}</a>`).join(', ')}${hijos.length > 6 ? '…' : ''}</dd>` : ''}
      ${e[8] ? `<dt>Web</dt><dd><a href="${esc(e[8])}" target="_blank" rel="noopener">${esc(e[8].replace(/^https?:\/\//, ''))}</a></dd>` : ''}
      ${tamb.length ? `<dt>También conocida como</dt><dd>${esc(tamb.join(' · '))}</dd>` : ''}
      ${incl.length ? `<dt>Incluye</dt><dd>${incl.map(x => `<a href="#" data-falias="${x.j}">${esc(D.alias[x.j].n)}</a> (${fmt(D.alias[x.j].cnt)} publicaciones)`).join(', ')}</dd>` : ''}
      ${orgs.length ? `<dt>Órganos internos</dt><dd>${fmt(orgs.length)} en DIR3, como ${esc(orgs.slice(0, 3).map(x => x.n).join('; '))}</dd>` : ''}
      <dt>Identificador</dt><dd><code>${esc(e[0])}</code></dd></dl>
      ${fi ? `<h3>Qué hace</h3><p>${esc(fi[0])}</p>${fi[2] ? `<p>${esc(fi[2])}</p><p class="nota">Fuente: <a href="${esc(fi[3])}" target="_blank" rel="noopener">Wikipedia</a> (CC BY-SA 4.0)</p>` : fi[1] ? `<p>${esc(fi[1])}</p>` : ''}
        <h3>Dónde publica sus ofertas</h3><ul>${can || '<li>Sin canales identificados.</li>'}</ul>` : '<p class="nota">Cargando ficha…</p>'}
      <h3>Empleo publicado (2021–hoy)</h3>
      <p>${fmt(A.n)} publicaciones · ${fmt(A.conv)} convocatorias de empleo · ${fmt(A.plazas)} plazas donde consta${fu ? `<br><small class="nota">Fuentes: ${esc(fu)}</small>` : ''}</p>
      ${A.n ? `<div class="barras">${anyos.map(([a, r]) => `<div class="br"><span class="t">${a}</span><span class="b"><i style="width:${(100 * r[1] / maxA).toFixed(1)}%"></i></span><span class="v">${fmt(r[1])} conv.</span></div>`).join('')}</div>
      <h3 style="margin-top:14px">Últimas publicaciones</h3><ul>${ult.map(j => { const x = textoFila(j), u = urlFila(x); return `<li>${fechaTxt(fechaDe(j))} · ${esc(fuenteNom(M.dic.boletin[C.boletin[j]]))} · ${esc(lab('acto', M.dic.tipo_acto[C.acto[j]]))}: ${x ? esc(x[0].slice(0, 110)) : '…'} ${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">Ver</a>` : ''}${conDocs(j) ? ` · <a href="#" data-conv="${j}">documentos</a>` : ''}${conCrono(j) ? ` · <a href="#" data-crono="${j}">cronología</a>` : ''}</li>`; }).join('')}</ul>` : '<p class="nota">No hay publicaciones suyas en las fuentes recogidas. Puede publicar en boletines que aún no cubrimos o solo en su web.</p>'}
      <div class="acciones"><button class="btn btn-primary" type="button" data-filtra="${i}">Filtrar el panel por esta entidad</button><button class="btn" type="button" data-informe="${i}">Informe de esta entidad</button></div></div>`;
  };
  render(FI ? FI[i] : null);
  if (!dlg.open) { try { dlg.showModal(); } catch (er) { dlg.setAttribute('open', ''); } }
  const tareas = [];
  if (ult.some(j => !textoFila(j))) tareas.push(cargarTextos(ult));
  if (!FI) tareas.push((cargandoFichas = cargandoFichas || bajar('datos/fichas.json', 10.7e6, () => {})).then(x => { FI = x; }).catch(() => { cargandoFichas = null; }));
  if (tareas.length) { await Promise.all(tareas); if (dlg.open) render(FI ? FI[i] : null); }
}
$('#ficha').addEventListener('click', e => {
  const t = e.target, dlg = $('#ficha');
  if (t === dlg || t.closest('[data-cerrar]')) { dlg.close(); return; }
  const f = t.closest('[data-ficha]'); if (f) { e.preventDefault(); abrirFicha(+f.dataset.ficha); return; }
  const cv = t.closest('[data-conv]'); if (cv) { e.preventDefault(); dlg.close(); abrirConv(+cv.dataset.conv); return; }
  const cr = t.closest('[data-crono]'); if (cr) { e.preventDefault(); dlg.close(); abrirCrono(+cr.dataset.crono); return; }
  const fa = t.closest('[data-falias]'); if (fa) { e.preventDefault(); F.alias = +fa.dataset.falias; F.ent = -1; dlg.close(); location.hash = 'panel'; todo(); return; }
  const fl = t.closest('[data-filtra]'); if (fl) { F.ent = +fl.dataset.filtra; dlg.close(); location.hash = 'panel'; todo(); return; }
  const inf = t.closest('[data-informe]'); if (inf) { F.ent = +inf.dataset.informe; dlg.close(); location.hash = 'informe'; todo(); }
});

// ---------- documentos de una convocatoria (BOE: por su id; otros boletines: por la URL del anuncio) ----------
let DOC = null, cargandoDoc = null;
const conDocs = i => D.conv[i] === 1;
const idBoe = x => { const m = x && x[1] && x[1].match(/BOE-A-(\d{4}-\d+)/); return m ? m[1] : ''; };
async function docs() {
  if (DOC) return DOC;
  cargandoDoc = cargandoDoc || bajar('datos/documentos.json', 6.5e6, () => {});
  try { DOC = await cargandoDoc; } catch (er) { cargandoDoc = null; throw er; }
  return DOC;
}
const SECC = [
  ['bases', 'Bases', 'Dónde están las bases completas que rigen el proceso.'],
  ['temario', 'Temario', ''],
  ['solicitud', 'Solicitud e inscripción', 'Dónde y cómo se presenta la solicitud (modelo, inscripción electrónica, tasa).'],
  ['web', 'Web del proceso', 'Páginas oficiales donde el órgano convocante publica anuncios, ejercicios y plantillas.'],
  ['examen', 'Exámenes de convocatorias anteriores', 'Enunciados oficiales publicados por el órgano convocante, de esta o de convocatorias anteriores del mismo cuerpo o puesto.'],
  ['plantilla', 'Plantillas de respuestas', ''],
  ['seguimiento', 'Seguimiento en el BOE', 'Disposiciones posteriores de este proceso: admitidos, tribunal, aprobados, nombramientos…'],
  ['anterior', 'Convocatorias anteriores del mismo cuerpo o puesto', 'Útiles para buscar sus ejercicios en la web del convocante.'],
];
async function abrirConv(i) {
  const dlg = $('#conv'), e = C.ent[i] !== 65535 ? E[C.ent[i]] : null, f = fechaDe(i);
  if (!dlg.open) { dlg.innerHTML = '<div class="in"><p class="nota">Cargando documentos…</p></div>'; try { dlg.showModal(); } catch (er) { dlg.setAttribute('open', ''); } }
  await Promise.all([cargarTextos([i]), examenes()]);
  const x = textoFila(i), id = idBoe(x);
  const boePdf = `https://www.boe.es/boe/dias/${f.slice(0, 4)}/${f.slice(5, 7)}/${f.slice(8, 10)}/pdfs/BOE-A-${id}.pdf`;
  const tit = C.puesto[i] ? M.puestos[C.puesto[i]] : x ? x[0].split(' | ')[0] : 'Convocatoria';
  const cab = `<div class="cab"><div><h2 style="margin:0 0 4px">${esc(String(tit).slice(0, 160))}</h2>
    <p class="sub">${e ? `<a href="#" data-ficha="${C.ent[i]}">${esc(e[1])}</a> · ` : ''}${fechaTxt(f)}${C.plazas[i] !== 65535 ? ` · ${fmt(C.plazas[i])} plazas` : ''}${id ? ` · <a href="https://www.boe.es/diario_boe/txt.php?id=BOE-A-${esc(id)}" target="_blank" rel="noopener">BOE-A-${esc(id)}</a>` : ''}</p>${plazoDe(i) || EXF.has(i) ? `<p class="fechas-conv"><a href="#" data-crono="${i}">Ver cronología</a> ${plazoHtml(i)}${(EXF.get(i) || []).map(k => ` <span class="tag badge t-examen">${esc(EX[k][3])}: ${esc(fechaLarga(EX[k][1]))}${EX[k][2] ? ', ' + esc(EX[k][2]) : ''}</span>`).join('')}</p>` : ''}</div>
    <button class="btn cerrar" type="button" data-cerrar>Cerrar</button></div>`;
  dlg.innerHTML = `<div class="in">${cab}<p class="nota">Cargando documentos…</p></div>`;
  let D2;
  try { D2 = await docs(); } catch (er) { dlg.innerHTML = `<div class="in">${cab}<p>No se pudieron cargar los documentos (${esc(er.message)}).</p></div>`; return; }
  const lista = D2.conv[id || (x && x[1]) || ''];
  const por = {};
  for (const d of lista || []) (por[D2.tipos[d[0]]] = por[D2.tipos[d[0]]] || []).push({t: D2.titulos[d[1]], u: d[2] < 0 ? boePdf : D2.urls[d[2]], c: D2.confianza[d[3]], a: d[4]});
  const dominio = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (er) { return ''; } };
  const enlace = x => `<a href="${esc(x.u)}" target="_blank" rel="noopener">${esc(x.t)}</a>${/^Web del proceso/.test(x.t) ? ` <span class="nota">${esc(dominio(x.u))}</span>` : ''}${x.a && !String(x.t).includes(x.a) ? ` <span class="tag">${esc(x.a)}</span>` : ''}${x.c === 'probable' ? ' <span class="tag">sin verificar</span>' : ''}${x.c === 'boletin_citado' ? ' <span class="tag">portada del boletín</span>' : ''}`;
  const secc = SECC.map(([k, t, ayuda]) => {
    const xs = por[k] || [];
    if (!xs.length) {
      if (k === 'examen') return `<h3>${t}</h3><p class="nota">No hemos encontrado enunciados oficiales enlazados para este proceso. Revisa la web del proceso o las convocatorias anteriores.</p>`;
      if (k === 'plantilla' || k === 'seguimiento' || k === 'anterior') return '';
      return `<h3>${t}</h3><p class="nota">No identificado en el texto de la convocatoria.</p>`;
    }
    const lim = k === 'examen' ? 25 : 12;
    return `<h3>${t}</h3>${ayuda ? `<p class="nota">${ayuda}</p>` : ''}<ul>${xs.slice(0, lim).map(x => `<li>${enlace(x)}</li>`).join('')}</ul>${xs.length > lim ? `<p class="nota">y ${fmt(xs.length - lim)} más.</p>` : ''}`;
  }).join('');
  dlg.innerHTML = `<div class="in">${cab}${lista ? secc : '<p>Esta convocatoria aún no se ha analizado.</p>'}
    <p class="nota" style="margin-top:16px">Solo enlazamos documentos oficiales: boletines, sedes electrónicas y webs de los órganos convocantes. No copiamos los ficheros. «Portada del boletín»: el texto cita el número y la fecha del boletín, pero aún no tenemos el enlace al anuncio concreto. «Sin verificar»: lo habitual es que el temario sea un anexo de las bases, pero no lo hemos comprobado.</p></div>`;
}
async function cobDocs() {
  const el = $('#cob-docs'); if (!el) return;
  let D2; try { D2 = await docs(); } catch (er) { el.innerHTML = '<p class="nota">No se pudo cargar la cobertura de documentos.</p>'; return; }
  const c = D2.cobertura, tot = c.find(r => r.ambito === 'TOTAL') || {}, filas = c.filter(r => r.ambito !== 'TOTAL');
  const col = [['bases', 'Bases'], ['temario', 'Temario'], ['solicitud', 'Solicitud'], ['web', 'Web del proceso'], ['examen', 'Exámenes'], ['plantilla', 'Plantillas'], ['seguimiento', 'Seguimiento BOE'], ['anterior', 'Conv. anteriores']];
  const fila = (r, b) => `<tr><td>${b ? '<b>Total</b>' : esc((a => (a === 'sin_entidad' ? 'Sin entidad' : lab('ambito', a)))(r.ambito.replace(' (otros boletines)', '')) + (r.ambito.endsWith(' (otros boletines)') ? ' · otros boletines' : ' · BOE'))}</td><td class="n">${fmt(+r.convocatorias)}</td>${col.map(([k]) => `<td class="n">${pct(+r[k], +r.convocatorias)}</td>`).join('')}</tr>`;
  el.innerHTML = `<p>Para cada convocatoria de ingreso publicada en el BOE, y para las de diarios autonómicos, BOP y CIDO cuyo anuncio ya se ha leído, se lee su texto completo y se enlazan sus documentos oficiales (botón «Documentos» en Publicaciones). Las <b>bases</b> están en el propio BOE (Estado, comunidades, universidades) o en el boletín que cita el anuncio (casi siempre el BOP en ayuntamientos y diputaciones). En las entidades locales el <b>temario</b> va dentro de esas bases. Los <b>exámenes</b> solo aparecen cuando el convocante los publica en una web que hemos podido leer.</p>
  <div class="scroll"><div class="card tabla"><div class="table-responsive"><table class="table table-vcenter card-table"><thead><tr><th>Ámbito</th><th class="n">Convocatorias</th>${col.map(([, t]) => `<th class="n">${t}</th>`).join('')}</tr></thead><tbody>${filas.map(r => fila(r)).join('')}${fila(tot, true)}</tbody></table></div></div></div>
  <p class="nota">Porcentaje de convocatorias con al menos un enlace de ese tipo. El temario «sin verificar» (dentro de las bases de otro boletín) no cuenta: son ${fmt(+tot.temario_probable || 0)} convocatorias más.</p>`;
}
$('#conv').addEventListener('click', e => {
  const t = e.target, dlg = $('#conv');
  if (t === dlg || t.closest('[data-cerrar]')) { dlg.close(); return; }
  const cv = t.closest('[data-conv]'); if (cv) { e.preventDefault(); abrirConv(+cv.dataset.conv); return; }
  const cr = t.closest('[data-crono]'); if (cr) { e.preventDefault(); dlg.close(); abrirCrono(+cr.dataset.crono); return; }
  const f = t.closest('[data-ficha]'); if (f) { e.preventDefault(); dlg.close(); abrirFicha(+f.dataset.ficha); }
});

// ---------- eventos de la zona principal ----------
$('.main').addEventListener('click', async e => {
  const t = e.target;
  const m = t.closest('[data-m]'); if (m) { metrica = m.dataset.m; store.set('mep-metrica', metrica); render(); return; }
  const b = t.closest('[data-fk]'); if (b) { toggleSel(b.dataset.fk, b.dataset.fv); return; }
  const al = t.closest('[data-alias]'); if (al) { F.alias = +al.dataset.alias; F.q = ''; pagPub = 0; montarFiltros2(); todo(); return; }
  const en = t.closest('[data-ent]'); if (en) { e.preventDefault(); abrirFicha(+en.dataset.ent); return; }
  const cv = t.closest('[data-conv]'); if (cv) { e.preventDefault(); abrirConv(+cv.dataset.conv); return; }
  const q = t.closest('[data-q]'); if (q) { F.q = q.dataset.q; $('#q').value = F.q; todo(); return; }
  const pg = t.closest('[data-pag]'); if (pg) { pagPub += +pg.dataset.pag; render(); scrollTo(0, 0); return; }
  const pe = t.closest('[data-pe]'); if (pe) { pagEnt += +pe.dataset.pe; render(); scrollTo(0, 0); return; }
  const a = t.closest('[data-acc]'); if (!a) return;
  const acc = a.dataset.acc;
  if (acc === 'copiamd') { copiar(ultimoInforme.md); return; }
  if (acc === 'md') { descargar(nombreFich('md'), ultimoInforme.md, 'text/markdown;charset=utf-8'); return; }
  if (acc === 'imprimir') { try { window.print(); } catch (er) {} setTimeout(() => aviso('Si no se abre el diálogo de impresión (vista previa), abre la web en su propia pestaña o usa «Copiar informe».'), 400); return; }
  if (acc === 'copiacsv') { const pend = csvPubs(); try { await copiar(await pend); } catch (er) {} return; }
  if (acc === 'csv') descargar(nombreFich('csv'), await csvPubs(), 'text/csv;charset=utf-8');
});
$('.main').addEventListener('input', e => { if (e.target.id === 'qe') { clearTimeout(vEntidades.t); vEntidades.t = setTimeout(() => { qEnt = e.target.value; pagEnt = 0; render(); }, 200); } });
$('.main').addEventListener('change', e => { if (e.target.id === 'solo') { soloConPub = e.target.checked; pagEnt = 0; render(); } });

// ---------- temarios: qué oposiciones comparten temario ----------
let TM = null, cargandoTM = null, qTem = '', pagTem = 0, grupoTem = 0;
const trozosTem = new Map();
async function temarios() {
  if (TM) return TM;
  cargandoTM = cargandoTM || bajar('datos/temarios.json', 3e6, () => {});
  try { TM = await cargandoTM; } catch (er) { cargandoTM = null; throw er; }
  return TM;
}
async function temasDe(i) {
  const k = Math.floor(i / TM.trozo);
  if (!trozosTem.has(k)) trozosTem.set(k, fetch(`datos/temas/${String(k).padStart(3, '0')}.json`).then(r => r.json()));
  return (await trozosTem.get(k))[i % TM.trozo];
}
const pctN = x => Math.round(100 * x) + ' %';
const nomTem = t => t[4] + (t[5] ? ' · ' + t[5].replace(/^(Área de especialización|Especialidad|Perfil)\s*:?\s*/i, '') : '');
async function vTemarios() {
  const el = $('#v-temarios');
  if (!TM) { el.innerHTML = '<p class="nota">Cargando temarios…</p>'; try { await temarios(); } catch (er) { el.innerHTML = `<p>No se pudieron cargar los temarios (${esc(er.message)}).</p>`; return; } if (vista !== 'temarios') return; }
  if (!GR) { try { await grafo(); } catch (er) {} if (vista !== 'temarios') return; }
  const T = TM.t, q = norm(qTem).split(/\s+/).filter(Boolean);
  const idx = []; for (let i = 0; i < T.length; i++) { const t = T[i]; if (grupoTem && t[8] !== grupoTem) continue; if (GR && !pasaCat(t[0])) continue; if (q.length) { const h = norm(t[2] + ' ' + t[4] + ' ' + t[5] + ' ' + (t[11] || '') + ' ' + (t[12] || '')); if (!q.every(w => h.includes(w))) continue; } idx.push(i); }
  idx.sort((a, b) => (T[b][1] > T[a][1]) - (T[b][1] < T[a][1]));
  if (ordenDom && DOM.size && GR) idx.sort((a, b) => ((cobT(T[b][0]) || {}).cub || 0) - ((cobT(T[a][0]) || {}).cub || 0));
  const tam = 50, pags = Math.max(1, Math.ceil(idx.length / tam)); pagTem = Math.min(pagTem, pags - 1);
  const conv = new Set(T.map(t => t[0].split('#')[0])).size, enG = T.filter(t => t[8]).length;
  const gs = TM.grupos.slice(0, 15), mu = TM.materias_uso.filter(m => m.materia !== 'especifica').slice(0, 12);
  el.innerHTML = `<p class="titular">${GR && hayCat() ? `${fmt(idx.length)} de ${fmt(T.length)} temarios (tu categoría)` : `${fmt(T.length)} temarios de ${fmt(conv)} convocatorias`}</p>
  <p>Temas de cada temario publicado en el BOE, los diarios autonómicos, los BOP o el CIDO, agrupados por materia. Dos oposiciones <b>comparten temario</b> cuando una parte de sus temas trata la misma norma o el mismo contenido; son <b>afines</b> cuando cada una tiene al menos el 60 % de sus temas en la otra. ${fmt(enG)} temarios están en algún grupo afín.</p>
  <div class="aviso-cob">Solo temarios que vienen en el texto de la convocatoria o en las bases que enlaza su anuncio. Faltan los boletines que aún no recogemos (varios BOP, Murcia, País Vasco, Asturias, Cantabria) y los temarios que solo se publican en la sede electrónica del convocante.</div>
  <div class="grid2"><div><h3>Grupos de oposiciones afines</h3><div class="scroll"><table class="table"><thead><tr><th>Puesto</th><th class="n">Temarios</th><th class="n">Entidades</th><th class="n">Temas comunes a todos</th></tr></thead><tbody>
  ${gs.map(g => `<tr><td><a href="#temarios" data-tgrupo="${g[0]}">${esc(g[3])}</a></td><td class="n">${fmt(g[1])}</td><td class="n">${fmt(g[2])}</td><td class="n">${fmt(g[4])}</td></tr>`).join('') || '<tr><td colspan="4" class="nota">Sin grupos.</td></tr>'}</tbody></table></div></div>
  <div><h3>Materias más repetidas</h3><div class="barras">${mu.map(m => `<div class="br"><span class="t">${esc(m.etiqueta || m.materia)}</span><span class="b"><i style="width:${(100 * m.parte).toFixed(1)}%"></i></span><span class="v">${pctN(+m.parte)}</span></div>`).join('')}</div><p class="nota">Parte de los temarios que incluyen algún tema de cada materia.</p></div></div>
  ${GR ? panelDomino() : ''}
  <h3>Temarios</h3>
  <div class="filtros-linea"><input id="qt" type="search" class="form-control" placeholder="Buscar puesto o entidad…" value="${esc(qTem)}">${grupoTem ? ` <button class="btn" type="button" data-tgrupo="0">Quitar grupo ${grupoTem}</button>` : ''}</div>
  <p class="nota">${fmt(idx.length)} temarios${DOM.size && GR ? ` · <button class="btn-txt" type="button" data-domorden>${ordenDom ? 'Ordenar por fecha' : 'Ordenar por lo que ya llevas'}</button>` : ''}</p>
  <div class="scroll"><table class="table"><thead><tr><th>Fecha</th><th>Entidad</th><th>Puesto</th><th class="n">Temas</th><th class="n">Afines</th><th></th></tr></thead><tbody>
  ${idx.slice(pagTem * tam, pagTem * tam + tam).map(i => { const t = T[i], a = (TM.af[i] || []); const top = a[0]; return `<tr><td class="n">${esc(fechaTxt(t[1]))}</td><td>${esc(t[2])}</td><td>${esc(nomTem(t))}${catTxt(t[0]) ? `<br><small class="nota">${esc(catTxt(t[0]))}</small>` : ''}</td><td class="n">${fmt(t[6])}${DOM.size && GR ? celdaDom(t[0]) : ''}</td><td class="n">${a.length ? `${fmt(a.length)}<br><small class="nota">máx. ${pctN(top[2])}</small>` : ''}</td><td><button class="btn-txt" type="button" data-tem="${i}">Ver temas</button></td></tr>`; }).join('')}</tbody></table></div>
  <div class="pag"><button class="btn" data-tpag="-1" ${pagTem ? '' : 'disabled'} type="button">Anteriores</button><span>Página ${pagTem + 1} de ${fmt(pags)}</span><button class="btn" data-tpag="1" ${pagTem < pags - 1 ? '' : 'disabled'} type="button">Siguientes</button></div>`;
}
async function abrirTem(i, cmp) {
  const dlg = $('#tem'), t = TM.t[i];
  if (!dlg.open) { dlg.innerHTML = '<div class="in"><p class="nota">Cargando temas…</p></div>'; try { dlg.showModal(); } catch (er) { dlg.setAttribute('open', ''); } }
  const d = await temasDe(i), o = cmp != null ? await temasDe(cmp) : null;
  const comunes = o ? new Set(o.t.map(x => x[4])) : null;
  const mats = t[9].map(([m, n]) => `<span class="tag">${esc(TM.materias[m])}: ${n}</span>`).join(' ');
  const af = TM.af[i] || [];
  const porBloque = d.b.map((b, k) => [b, d.t.filter(x => x[0] === k)]);
  dlg.innerHTML = `<div class="in"><div class="cab"><div><h2 style="margin:0 0 4px">${esc(nomTem(t))}</h2>
    <p class="sub">${esc(t[2])} · ${esc(fechaTxt(t[1]))} · ${fmt(t[6])} temas${t[11] ? ` · Catálogo: ${esc(t[11])}${t[12] ? ` (${esc(t[12])})` : ''}` : ''} · <a href="${esc(t[10])}" target="_blank" rel="noopener">Ver anuncio</a></p></div>
    <button class="btn cerrar" type="button" data-cerrar>Cerrar</button></div>
    <p>${mats}</p>
    <h3>Oposiciones que comparten temario</h3>
    ${af.length ? `<div class="scroll"><table class="table"><thead><tr><th>Puesto</th><th>Entidad</th><th class="n">Temas comunes</th><th class="n">De este temario</th><th class="n">Del otro</th><th></th></tr></thead><tbody>
    ${af.map(([j, n, pa, pb]) => { const u = TM.t[j]; return `<tr${cmp === j ? ' class="sel"' : ''}><td><a href="#" data-tem="${j}">${esc(nomTem(u))}</a></td><td>${esc(u[2])}<br><small class="nota">${esc(fechaTxt(u[1]))}</small></td><td class="n">${fmt(n)}</td><td class="n">${pctN(pa)}</td><td class="n">${pctN(pb)}</td><td><button class="btn-txt" type="button" data-tcmp="${i},${j}">${cmp === j ? 'Comparando' : 'Comparar'}</button></td></tr>`; }).join('')}</tbody></table></div>` : '<p class="nota">No hemos encontrado otros temarios del BOE con temas en común.</p>'}
    <h3>Temas${o ? ` <small class="nota">(marcados ✓ los que también están en «${esc(nomTem(TM.t[cmp]))}»)</small>` : ''}</h3>
    ${porBloque.map(([b, xs]) => `${b ? `<h4>${esc(b)}</h4>` : ''}<ol class="temas">${xs.map(x => `<li value="${x[1]}">${comunes ? (comunes.has(x[4]) ? '<b title="Tema común">✓</b> ' : '<span class="nota">·</span> ') : ''}${esc(x[2])} <span class="tag">${esc(TM.materias[x[3]])}</span></li>`).join('')}</ol>`).join('')}
    <p class="nota">Dos temas cuentan como el mismo cuando citan la misma norma principal dentro de la misma materia (por ejemplo, todos los temas de la Ley 39/2015) o cuando su texto coincide. Es una aproximación: revisa el temario oficial en el BOE.</p></div>`;
}
$('#tem').addEventListener('click', e => {
  const t = e.target, dlg = $('#tem');
  if (t === dlg || t.closest('[data-cerrar]')) { dlg.close(); return; }
  const c = t.closest('[data-tcmp]'); if (c) { const [a, b] = c.dataset.tcmp.split(',').map(Number); abrirTem(a, b); return; }
  const x = t.closest('[data-tem]'); if (x) { e.preventDefault(); abrirTem(+x.dataset.tem); }
});
$('.main').addEventListener('click', e => {
  const t = e.target;
  const x = t.closest('[data-tem]'); if (x) { e.preventDefault(); abrirTem(+x.dataset.tem); return; }
  const g = t.closest('[data-tgrupo]'); if (g) { e.preventDefault(); grupoTem = +g.dataset.tgrupo; pagTem = 0; vTemarios(); return; }
  const p = t.closest('[data-tpag]'); if (p) { pagTem += +p.dataset.tpag; vTemarios(); scrollTo(0, 0); }
});
$('.main').addEventListener('input', e => { if (e.target.id === 'qt') { clearTimeout(vTemarios.t); vTemarios.t = setTimeout(() => { qTem = e.target.value; pagTem = 0; vTemarios().then(() => { const q = $('#qt'); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }); }, 250); } });

// ---------- fechas de examen (BOE) ----------
let EX = null, EXF = new Map(), cargandoEX = null;
async function examenes() {
  if (EX) return EX;
  cargandoEX = cargandoEX || bajar('datos/examenes.json', 1e6, () => {});
  try { EX = await cargandoEX; } catch (er) { EX = []; }
  EXF = new Map(); EX.forEach((x, k) => { if (!EXF.has(x[0])) EXF.set(x[0], []); EXF.get(x[0]).push(k); });
  return EX;
}
const boeUrl = id => `https://www.boe.es/diario_boe/txt.php?id=${encodeURIComponent(id)}`;
function exHtml(i) {
  const ks = EXF.get(i); if (!ks) return '';
  return ks.slice(0, 4).map(k => { const x = EX[k]; return `<br><span class="tag badge t-examen">${esc(x[3])}: ${fechaTxt(isoDia(x[1]))}${x[2] ? ' ' + esc(x[2]) : ''}</span>`; }).join('');
}

// ---------- calendario ----------
const TIPOS_CAL = {
  conv: ['Convocatorias publicadas', 'Se publica la convocatoria en el boletín'],
  plazo: ['Fin del plazo de solicitud', 'Último día estimado para presentar la solicitud (solo BOE)'],
  examen: ['Exámenes', 'Fecha de un ejercicio anunciada en el BOE'],
  anuncio: ['Anuncios de examen', 'Publicación que anuncia fecha, hora o lugar de un ejercicio']
};
let calMes = null, calDia = -1, calTipos = new Set(store.get('mep-cal-tipos') || Object.keys(TIPOS_CAL)), RC = null, RCk = '';
function filtradoCalendario() {
  // el calendario recorre todos los años: aplica los demás filtros, pero no «Desde/Hasta»
  const k = JSON.stringify(Object.assign({}, F, {desde: 0, hasta: 0}));
  if (RC && RCk === k) return RC;
  const R0 = R, d = F.desde, h = F.hasta;
  F.desde = D.minA; F.hasta = D.maxA; filtrar(); RC = R; R = R0; F.desde = d; F.hasta = h; store.set('mep-filtros3', F);
  RCk = k; return RC;
}
function eventosCal(RCx) {
  const ev = new Map(), add = (dia, t, v) => { let x = ev.get(dia); if (!x) ev.set(dia, x = {conv: [], plazo: [], examen: [], anuncio: []}); x[t].push(v); };
  const marca = new Uint8Array(N);
  for (const i of RCx.idx) { marca[i] = 1; if (D.conv[i]) add(C.dia[i], 'conv', i); if (C.anex && C.anex[i]) add(C.dia[i], 'anuncio', i); if (C.pfin && C.pfin[i]) add(C.pfin[i], 'plazo', i); }
  for (const i of RCx.dups) { marca[i] = 1; if (C.pfin && C.pfin[i]) add(C.pfin[i], 'plazo', i); }
  (EX || []).forEach((x, k) => { if (marca[x[0]] || (x[6] >= 0 && marca[x[6]])) add(x[1], 'examen', k); });
  return ev;
}
const mesDe = d => { const x = new Date(DIA0MS + d * 864e5); return x.getUTCFullYear() * 12 + x.getUTCMonth(); };
const diaDeMes = (m, dd = 1) => Math.round((Date.UTC(Math.floor(m / 12), m % 12, dd) - DIA0MS) / 864e5);
let turnoCal = 0;
async function vCalendario() {
  const el = $('#v-calendario'), mio = ++turnoCal;
  if (!EX) { el.innerHTML = '<p class="nota">Cargando calendario…</p>'; await examenes(); if (mio !== turnoCal || vista !== 'calendario') return; }
  const RCx = filtradoCalendario(), ev = eventosCal(RCx);
  if (calMes == null) calMes = mesDe(Math.min(HOY, diaIso(D.ultima) + 60));
  const y = Math.floor(calMes / 12), m = calMes % 12, d1 = diaDeMes(calMes), dN = diaDeMes(calMes + 1) - 1;
  const dow0 = (new Date(DIA0MS + d1 * 864e5).getUTCDay() + 6) % 7;
  const tot = {conv: 0, plazo: 0, examen: 0, anuncio: 0};
  for (let d = d1; d <= dN; d++) { const x = ev.get(d); if (x) for (const t in tot) tot[t] += x[t].length; }
  // tira del año: convocatorias por mes
  const porMes = new Array(12).fill(0); for (const [d, x] of ev) { const mm = mesDe(d); if (Math.floor(mm / 12) === y) porMes[mm % 12] += x.conv.length; }
  const maxM = Math.max(1, ...porMes);
  let celdas = ''; for (let k = 0; k < dow0; k++) celdas += '<div class="cal-d vacio"></div>';
  for (let d = d1; d <= dN; d++) {
    const x = ev.get(d), dd = d - d1 + 1, finde = ((dow0 + dd - 1) % 7) >= 5;
    const lin = x ? Object.keys(TIPOS_CAL).filter(t => calTipos.has(t) && x[t].length).map(t => `<span class="ev t-${t}">${fmt(x[t].length)} <small>${{conv: 'conv.', plazo: 'fin plazo', examen: 'examen', anuncio: 'anuncio'}[t]}${x[t].length > 1 ? {examen: 'es', anuncio: 's'}[t] || '' : ''}</small></span>`).join('') : '';
    celdas += `<button type="button" class="cal-d${d === HOY ? ' hoy' : ''}${d === calDia ? ' sel' : ''}${finde ? ' finde' : ''}${lin ? '' : ' sin'}" data-cdia="${d}"><b>${dd}</b>${lin}</button>`;
  }
  const leyenda = Object.entries(TIPOS_CAL).map(([t, [n, ayuda]]) => `<label class="ley t-${t}" title="${esc(ayuda)}"><input type="checkbox" class="form-check-input" data-ctipo="${t}" ${calTipos.has(t) ? 'checked' : ''}> <i></i>${n} <small>${fmt(tot[t])}</small></label>`).join('');
  el.innerHTML = `<p class="titular">Calendario de ${MESES_L[m]} de ${y}</p>
  <div class="cal-anyo">${porMes.map((n, k) => `<button type="button" class="${k === m ? 'on' : ''}" data-cmes="${y * 12 + k}" data-tip="${esc(`<b>${MESES_L[k]} ${y}</b><br>${fmt(n)} convocatorias publicadas`)}"><span>${MESES_L[k].slice(0, 3)}</span><i style="height:${(100 * n / maxM).toFixed(0)}%"></i></button>`).join('')}</div>
  <div class="cal-nav"><button class="btn" type="button" data-cmes="${calMes - 12}" title="Año anterior">«</button><button class="btn" type="button" data-cmes="${calMes - 1}">‹ ${MESES_L[(m + 11) % 12]}</button>
  <button class="btn btn-primary" type="button" data-cmes="${mesDe(HOY)}" data-choy="1">Hoy</button>
  <button class="btn" type="button" data-cmes="${calMes + 1}">${MESES_L[(m + 1) % 12]} ›</button><button class="btn" type="button" data-cmes="${calMes + 12}" title="Año siguiente">»</button></div>
  <div class="cal-ley">${leyenda}</div>
  <div class="cal">${DIAS_S.map(x => `<div class="cal-h">${x}</div>`).join('')}${celdas}</div>
  <div id="cal-det"></div>
  <p class="nota">El calendario usa todos los filtros de la izquierda salvo «Desde / Hasta»: muévete con los meses. Las convocatorias se marcan el día en que se publican; el fin del plazo de solicitud se estima con la duración que indica el BOE (sin festivos autonómicos ni locales) y las fechas de examen salen del texto de los anuncios del BOE${EX.length ? '' : ' (aún no hay ninguna leída: se rellenan cuando se ejecute la recogida diaria)'}. Los anuncios de examen de otros boletines se marcan el día en que se publican; la fecha concreta está en el anuncio.</p>`;
  await calDetalle(ev, mio);
}
async function calDetalle(ev, mio) {
  const box = $('#cal-det'); if (!box) return;
  let titulo, items = [];
  if (calDia >= 0) {
    const x = ev.get(calDia) || {conv: [], plazo: [], examen: [], anuncio: []};
    titulo = fechaLarga(calDia);
    for (const t of ['examen', 'plazo', 'conv', 'anuncio']) if (calTipos.has(t)) for (const v of x[t]) items.push([t, calDia, v]);
  } else {
    // agenda: lo que viene en los próximos 30 días desde hoy
    titulo = 'Próximos 30 días';
    for (const t of ['examen', 'plazo']) for (let d = HOY; d <= HOY + 30; d++) { const x = ev.get(d); if (x && calTipos.has(t)) for (const v of x[t]) items.push([t, d, v]); }
  }
  const lim = 200, vis = items.slice(0, lim);
  const filasDe = vis.map(([t, d, v]) => t === 'examen' ? EX[v][0] : v);
  const pinta = () => {
    const li = ([t, d, v]) => {
      const i = t === 'examen' ? EX[v][0] : v, e = C.ent[i] !== 65535 ? E[C.ent[i]] : null, x = textoFila(i), u = t === 'examen' ? boeUrl(EX[v][5]) : urlFila(x);
      const que = t === 'examen' ? `<b>${esc(EX[v][3])}</b>${EX[v][2] ? ` a las ${esc(EX[v][2])}` : ''}` : t === 'plazo' ? `<b>Último día de solicitud</b> <small class="nota">(publicada el ${fechaTxt(fechaDe(i))})</small>` : t === 'conv' ? '<b>Convocatoria publicada</b>' : '<b>Anuncio de examen</b>';
      return `<li class="cal-it t-${t}"><span class="cal-f">${calDia < 0 ? fechaTxt(isoDia(d)).slice(0, 5) : ''}</span><div>${que} · ${e ? `<a href="#calendario" data-ent="${C.ent[i]}">${esc(e[1])}</a>` : '<span class="nota">Sin entidad</span>'}<br>${x ? esc(x[0]) : '<span class="nota">…</span>'}
        ${t === 'examen' ? `<br><small class="nota">${esc(EX[v][4])}</small>` : ''}<br><small>${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${t === 'examen' ? 'Anuncio en el BOE' : 'Ver publicación'}</a>` : ''}${conDocs(i) ? ` · <a href="#" data-conv="${i}">Documentos</a>` : ''}${conCrono(i) ? ` · <a href="#" data-crono="${i}">Cronología</a>` : ''} · ${esc(fuenteNom(M.dic.boletin[C.boletin[i]]))}</small></div></li>`;
    };
    box.innerHTML = `<h2>${titulo}${calDia >= 0 ? ` <button class="btn-txt" type="button" data-cdia="-1">Ver próximos 30 días</button>` : ''}</h2>
      ${items.length ? `<ul class="cal-lista">${vis.map(li).join('')}</ul>${items.length > lim ? `<p class="nota">y ${fmt(items.length - lim)} más: acota con los filtros.</p>` : ''}` : `<p class="nota">${calDia >= 0 ? 'Nada este día con los filtros y tipos marcados.' : 'No hay fines de plazo ni exámenes en los próximos 30 días con estos filtros. Pulsa un día del calendario para ver lo que se publicó.'}</p>`}`;
  };
  pinta();
  if (filasDe.some(i => !textoFila(i))) { await cargarTextos(filasDe); if (mio === turnoCal && vista === 'calendario') pinta(); }
}
$('.main').addEventListener('click', e => {
  const t = e.target;
  const o = t.closest('[data-orden]'); if (o) { e.preventDefault(); ordenPub = o.dataset.orden; store.set('mep-orden', ordenPub); pagPub = 0; render(); return; }
  const cm = t.closest('[data-cmes]'); if (cm) { calMes = +cm.dataset.cmes; calDia = cm.dataset.choy ? HOY : -1; render(); return; }
  const cd = t.closest('[data-cdia]'); if (cd) { const d = +cd.dataset.cdia; calDia = calDia === d ? -1 : d; render(); if (calDia >= 0) $('#cal-det').scrollIntoView({behavior: 'smooth', block: 'start'}); }
});
$('.main').addEventListener('change', e => {
  if (e.target.id === 'orden-pub') { ordenPub = e.target.value; store.set('mep-orden', ordenPub); pagPub = 0; render(); }
  const ct = e.target.dataset && e.target.dataset.ctipo; if (ct) { e.target.checked ? calTipos.add(ct) : calTipos.delete(ct); store.set('mep-cal-tipos', [...calTipos]); render(); }
});

// ---------- cronología de una convocatoria ----------
let CR = null, cargandoCR = null;
async function cronologia() {
  if (CR) return CR;
  cargandoCR = cargandoCR || bajar('datos/cronologia.json', 2e6, () => {});
  try { CR = (await cargandoCR).c; } catch (er) { CR = {}; }
  return CR;
}
const conCrono = i => D.conv[i] === 1;
function miniMes(m, marcas) {
  const d1 = diaDeMes(m), dN = diaDeMes(m + 1) - 1, dow0 = (new Date(DIA0MS + d1 * 864e5).getUTCDay() + 6) % 7;
  let h = ''; for (let k = 0; k < dow0; k++) h += '<span></span>';
  for (let d = d1; d <= dN; d++) { const x = marcas.get(d); h += x ? `<span class="mk t-${x[0].t}${d === HOY ? ' hoy' : ''}" data-tip="${esc(`<b>${fechaLarga(d)}</b><br>` + x.map(e => esc(e.n)).join('<br>'))}">${d - d1 + 1}</span>` : `<span class="${d === HOY ? 'hoy' : ''}">${d - d1 + 1}</span>`; }
  return `<div class="mini"><b>${MESES_L[m % 12]} ${Math.floor(m / 12)}</b><div class="mini-g">${DIAS_S.map(x => `<i>${x[0]}</i>`).join('')}${h}</div></div>`;
}
async function abrirCrono(i) {
  const dlg = $('#crono');
  if (!dlg.open) { dlg.innerHTML = '<div class="in"><p class="nota">Cargando cronología…</p></div>'; try { dlg.showModal(); } catch (er) { dlg.setAttribute('open', ''); } }
  await Promise.all([cronologia(), examenes()]);
  const lista = CR[i] || [];
  const filasT = [i, ...lista.filter(x => x[0] >= 0).map(x => x[0])];
  await cargarTextos(filasT);
  const e = C.ent[i] !== 65535 ? E[C.ent[i]] : null, x0 = textoFila(i);
  const ev = [];  // {d, t, n (nombre corto), html}
  const enlace = (u, t) => u ? ` <a href="${esc(u)}" target="_blank" rel="noopener">${t}</a>` : '';
  ev.push({d: C.dia[i], t: 'conv', n: 'Convocatoria', html: `<b>Convocatoria</b> · ${esc(fuenteNom(M.dic.boletin[C.boletin[i]]))}<br>${esc(x0 ? x0[0] : '')}${enlace(urlFila(x0), 'Ver')}`});
  const p = plazoDe(i);
  if (p) { ev.push({d: p.ini, t: 'plazo', n: 'Abre el plazo de solicitud (aprox.)', html: '<b>Abre el plazo de solicitud</b> <small class="nota">(estimado)</small>'}); ev.push({d: p.fin, t: 'plazo', n: 'Último día de solicitud (aprox.)', html: '<b>Último día de solicitud</b> <small class="nota">(estimado, sin festivos autonómicos ni locales)</small>'}); }
  for (const k of EXF.get(i) || []) { const x = EX[k]; ev.push({d: x[1], t: 'examen', n: x[3], html: `<b>${esc(x[3])}</b>${x[2] ? ' a las ' + esc(x[2]) : ''}<br><small class="nota">${esc(x[4])}</small>${enlace(boeUrl(x[5]), 'Anuncio en el BOE')}`}); }
  for (const [k, d, o, et] of lista) {
    const x = k >= 0 ? textoFila(k) : null, acto = k >= 0 ? lab('acto', M.dic.tipo_acto[C.acto[k]]) : 'Disposición posterior';
    const t = k >= 0 && C.anex && C.anex[k] ? 'anuncio' : 'seg';
    ev.push({d, t, n: acto, html: `<b>${esc(acto)}</b>${k >= 0 ? ' · ' + esc(fuenteNom(M.dic.boletin[C.boletin[k]])) : ''}${o === 1 ? ' <span class="tag" title="Misma entidad y misma denominación del puesto, publicada después de la convocatoria: revisa que sea del mismo proceso">probable</span>' : ''}<br>${esc(x ? x[0] : et)}${k >= 0 ? enlace(urlFila(x), 'Ver') : ''}${k < 0 ? ' <small class="nota">(fecha de la resolución)</small>' : ''}`});
    for (const kk of k >= 0 ? EXF.get(k) || [] : []) { const y = EX[kk]; if (!ev.some(z => z.t === 'examen' && z.d === y[1])) ev.push({d: y[1], t: 'examen', n: y[3], html: `<b>${esc(y[3])}</b>${y[2] ? ' a las ' + esc(y[2]) : ''}${enlace(boeUrl(y[5]), 'Anuncio en el BOE')}`}); }
  }
  ev.sort((a, b) => a.d - b.d);
  const marcas = new Map(); for (const x of ev) { if (!marcas.has(x.d)) marcas.set(x.d, []); marcas.get(x.d).push(x); }
  // solo los meses con alguna publicación o fecha del proceso
  const meses = [...new Set(ev.map(x => mesDe(x.d)))].sort((a, b) => a - b).slice(0, 24).map(m => miniMes(m, marcas)).join('');
  const tit = C.puesto[i] ? M.puestos[C.puesto[i]] : x0 ? x0[0].split(' | ')[0] : 'Convocatoria';
  const dur = ev[ev.length - 1].d - ev[0].d;
  let ult = -1;
  dlg.innerHTML = `<div class="in"><div class="cab"><div><h2 style="margin:0 0 4px">Cronología: ${esc(String(tit).slice(0, 140))}</h2>
    <p class="sub">${e ? `<a href="#" data-ficha="${C.ent[i]}">${esc(e[1])}</a> · ` : ''}convocada el ${fechaTxt(fechaDe(i))}${C.plazas[i] !== 65535 ? ` · ${fmt(C.plazas[i])} plazas` : ''} · ${fmt(ev.length)} hitos${dur > 0 ? ` en ${dur > 60 ? Math.round(dur / 30.4) + ' meses' : dur + ' días'}` : ''}</p></div>
    <button class="btn cerrar" type="button" data-cerrar>Cerrar</button></div>
    <div class="cal-ley">${Object.entries({conv: 'Convocatoria', plazo: 'Plazo de solicitud', examen: 'Examen', anuncio: 'Anuncio de examen', seg: 'Otras publicaciones del proceso'}).filter(([t]) => ev.some(x => x.t === t)).map(([t, n]) => `<span class="ley t-${t}"><i></i>${n}</span>`).join('')}</div>
    <div class="minis">${meses}</div>
    <h3 style="margin-top:14px">Línea de tiempo</h3>
    <ol class="crono">${ev.map(x => { const sep = x.d - ult > 0 && ult >= 0 ? x.d - ult : 0; ult = x.d; return `<li class="t-${x.t}${x.d > HOY ? ' futuro' : ''}"><span class="cr-f">${fechaTxt(isoDia(x.d))}${sep > 1 ? `<small>+${sep} días</small>` : ''}</span><div>${x.html}</div></li>`; }).join('')}</ol>
    ${lista.length ? '' : '<p class="nota">No hemos encontrado publicaciones posteriores de este proceso en las fuentes recogidas.</p>'}
    <p class="nota">Publicaciones posteriores: las que el propio BOE enlaza a la convocatoria y, en ayuntamientos y otras entidades locales, las de la misma entidad con la misma denominación del puesto publicadas después (marcadas «probable»). ${conDocs(i) ? `<a href="#" data-conv="${i}">Ver documentos de la convocatoria</a>` : ''}</p></div>`;
}
$('#crono').addEventListener('click', e => {
  const t = e.target, dlg = $('#crono');
  if (t === dlg || t.closest('[data-cerrar]')) { dlg.close(); return; }
  const cv = t.closest('[data-conv]'); if (cv) { e.preventDefault(); dlg.close(); abrirConv(+cv.dataset.conv); return; }
  const f = t.closest('[data-ficha]'); if (f) { e.preventDefault(); dlg.close(); abrirFicha(+f.dataset.ficha); }
});
$('.main').addEventListener('click', e => { const c = e.target.closest('[data-crono]'); if (c) { e.preventDefault(); abrirCrono(+c.dataset.crono); } });

// ---------- ciclo ----------
const VISTAS = {panel: vPanel, calendario: vCalendario, entidades: vEntidades, publicaciones: vPublicaciones, temarios: vTemarios, informe: vInforme, cobertura: vCobertura};
function render() {
  for (const k in VISTAS) $('#v-' + k).hidden = k !== vista;
  for (const a of document.querySelectorAll('#vistas a')) a.classList.toggle('on', a.dataset.v === vista);
  VISTAS[vista]();
}
function pintarAlias() {
  const box = $('#alias-aviso'), Q = cacheQ;
  if (!F.q || !Q.al || !Q.al.length) { box.hidden = true; box.innerHTML = ''; return; }
  box.innerHTML = Q.al.map(j => { const a = D.alias[j], e = a.ent >= 0 ? E[a.ent] : null;
    return `<div class="al"><b>«${esc(a.n)}»</b>${a.otros.length ? ` <small class="nota">(también ${esc(a.otros.slice(0, 4).join(', '))})</small>` : ''}: ${a.nota ? esc(a.nota) + '. ' : e ? `es ${esc(e[1])}. ` : ''}${fmt(a.cnt)} publicaciones ${a.conPatron ? 'lo mencionan' : 'suyas'}.
      <span class="acciones" style="margin:6px 0 0"><button class="btn" type="button" data-alias="${j}">Filtrar por ${esc(a.n)}</button>${e ? `<button class="btn" type="button" data-ent="${a.ent}">Ficha de ${esc(e[1])}</button>` : ''}</span></div>`; }).join('') + '<p class="nota">La búsqueda ya incluye las publicaciones de estos alias.</p>';
  box.hidden = false;
}
function todo() { filtrar(); pintarFacetas(); pintarChips(); pintarAlias(); montarBuscaEnt.pinta(); render(); }
function ruta() { const h = location.hash.slice(1); vista = VISTAS[h] ? h : 'panel'; if (!R) todo(); else render(); }
// ---------- leyes: búsqueda inversa ley → convocatorias, con el peso real en el examen ----------
// Datos: datos/grafo.json (scripts/grafo/web.py).
let GR = null, cargandoGR = null, qLey = '', pagLey = 0, leyAbierta = null;
async function grafo() {
  if (GR) return GR;
  cargandoGR = cargandoGR || bajar('datos/grafo.json', 6e6, () => {});
  try { GR = await cargandoGR; } catch (er) { cargandoGR = null; throw er; }
  GR.pos = new Map(GR.n.map((x, i) => [x[0], i]));
  return GR;
}
const FUENTE_TXT = {bases: 'según bases', estimado: 'estimado', sin_peso: 'en temario, sin peso', sin_bases: 'sin bases leídas'};
const fuenteTag = f => `<span class="tag f-${f}" title="${esc({bases: 'Las bases reparten las preguntas por parte o bloque', estimado: 'Las bases dicen qué ejercicios puntúan y qué parte del temario cubren; dentro, reparto igual entre temas', sin_peso: 'Está en el temario pero ningún ejercicio que puntúa lo examina', sin_bases: 'Aún no hemos leído las bases de esta convocatoria'}[f])}">${esc(FUENTE_TXT[f])}</span>`;
const pesoTxt = p => p == null ? '' : (p >= 0.1 ? Math.round(100 * p) : (100 * p).toFixed(1).replace('.', ',')) + ' %';
const idxTem = () => { if (!TM) return new Map(); if (!TM._pos) TM._pos = new Map(TM.t.map((t, i) => [t[0], i])); return TM._pos; };
const convsDe = x => new Set(x[6].map(c => c[0].split('#')[0])).size;

async function vLeyes() {
  const el = $('#v-leyes');
  if (!GR || !TM) {
    el.innerHTML = '<p class="nota">Cargando leyes…</p>';
    try { await Promise.all([grafo(), temarios()]); } catch (er) { el.innerHTML = `<p>No se pudieron cargar las leyes (${esc(er.message)}).</p>`; return; }
    if (vista !== 'leyes') return;
  }
  const q = norm(qLey).split(/\s+/).filter(Boolean);
  const lista = GR.n.map(x => [x, hayCat() ? x[6].filter(c => pasaCat(c[0])) : x[6]]).filter(([x, f]) => f.length && (!q.length || q.every(w => norm(x[0] + ' ' + x[1]).includes(w))));
  if (hayCat()) { const nc = f => new Set(f.map(c => c[0].split('#')[0])).size; lista.forEach(r => { r[2] = nc(r[1]); }); lista.sort((a, b) => b[2] - a[2]); }
  const tam = 50, pags = Math.max(1, Math.ceil(lista.length / tam)); pagLey = Math.min(pagLey, pags - 1);
  const conPeso = new Set(); for (const x of GR.n) for (const c of x[6]) if (c[3] < 2) conPeso.add(c[0].split('#')[0]);
  el.innerHTML = `<p class="titular">${fmt(GR.n.length)} leyes y normas citadas en los temarios <span class="tag">en revisión</span></p>
  <p>Para cada norma, las convocatorias cuyo temario la pide y <b>cuánto pesa en la nota</b>: la parte de la nota de la oposición que depende de temas que citan esa norma, según la estructura del examen que fijan las bases (ejercicios que puntúan, máximos, qué bloques entran en cada uno). Que una ley esté en el temario no significa que puntúe: lo que no examina ningún ejercicio aparece como «en temario, sin peso».</p>
  <div class="aviso-cob">Peso calculado para ${fmt(conPeso.size)} convocatorias del BOE cuyas bases hemos leído. En las de otros boletines (CIDO, diarios autonómicos, BOP) aún no: salen como «sin bases leídas». Dentro de un ejercicio, si las bases no dicen cuántas preguntas van por bloque, el peso se reparte igual entre sus temas.</div>
  ${panelDomino()}
  <h3>Buscar una ley</h3>
  <div class="filtros-linea"><input id="ql" type="search" class="form-control" placeholder="Buscar ley: 39/2015, Constitución, protección de datos…" value="${esc(qLey)}"></div>
  <p class="nota">${fmt(lista.length)} normas${hayCat() ? ' citadas en temarios de esa categoría, de más a menos convocatorias' : ''}</p>
  <div class="scroll"><table class="table"><thead><tr><th>Norma</th><th>Ámbito</th><th class="n">Convocatorias</th><th class="n">Peso medio</th><th></th></tr></thead><tbody>
  ${lista.slice(pagLey * tam, pagLey * tam + tam).map(([x, f]) => { const i = GR.pos.get(x[0]); const ps = f.filter(c => c[2] != null && c[3] < 3); const pm = ps.length ? ps.reduce((s, c) => s + c[2], 0) / ps.length : null; return `<tr><td><a href="#leyes" data-ley="${i}">${esc(x[1])}</a>${x[3] === 0 ? ' <span class="tag f-sin_peso">derogada</span>' : ''}</td><td>${esc(x[5])}</td><td class="n">${fmt(new Set(f.map(c => c[0].split('#')[0])).size)}</td><td class="n">${pm == null ? '' : pesoTxt(pm)}</td><td><button class="btn-txt" type="button" data-ley="${i}">Ver</button> <button class="btn-txt" type="button" data-dom="${esc(x[0])}">${DOM.has(x[0]) ? '✓ La domino' : 'La domino'}</button></td></tr>`; }).join('')}</tbody></table></div>
  <div class="pag"><button class="btn" data-lpag="-1" ${pagLey ? '' : 'disabled'} type="button">Anteriores</button><span>Página ${pagLey + 1} de ${fmt(pags)}</span><button class="btn" data-lpag="1" ${pagLey < pags - 1 ? '' : 'disabled'} type="button">Siguientes</button></div>`;
}

function abrirLey(i) {
  const x = GR.n[i], dlg = $('#tem'), P = idxTem();
  delete dlg.dataset.tem;
  const filas = x[6].filter(c => pasaCat(c[0])).map(c => { const j = P.get(c[0]); const t = j != null ? TM.t[j] : null; return {c, j, t}; }).filter(r => r.t);
  filas.sort((a, b) => ((b.c[2] ?? -1) - (a.c[2] ?? -1)) || (b.t[1] > a.t[1]) - (b.t[1] < a.t[1]));
  const cuenta = [0, 0, 0, 0]; for (const r of filas) cuenta[r.c[3]]++;
  dlg.innerHTML = `<div class="in"><div class="cab"><div><h2 style="margin:0 0 4px">${esc(x[1])}</h2>
    <p class="sub">${esc(x[5] || '')}${x[2] ? ` · <a href="${esc(x[2])}" target="_blank" rel="noopener">Texto oficial</a>` : ''} · ${fmt(convsDe(x))} convocatorias${hayCat() ? ` (${fmt(new Set(filas.map(r => r.c[0].split('#')[0])).size)} de tu categoría: ${esc([...FGc, ...FPc].join(', '))})` : ''}</p></div>
    <button class="btn cerrar" type="button" data-cerrar>Cerrar</button></div>
    ${x[3] === 0 ? `<div class="aviso-cob">Esta norma ya no está vigente${x[4] ? `: la sustituye <b>${esc(x[4])}</b>` : ''}. Los temarios que aún la citan pueden estar desactualizados.</div>` : ''}
    <p>${GR.fuentes.map((f, k) => cuenta[k] ? `${fuenteTag(f)} ${fmt(cuenta[k])}` : '').filter(Boolean).join(' · ')}</p>
    <div class="scroll"><table class="table"><thead><tr><th>Fecha</th><th>Puesto</th><th>Entidad</th><th class="n">Temas</th><th class="n">Peso en la nota</th><th>Fuente</th></tr></thead><tbody>
    ${filas.slice(0, 400).map(({c, j, t}) => `<tr><td class="n">${esc(fechaTxt(t[1]))}</td><td><a href="#" data-tem="${j}">${esc(nomTem(t))}</a>${catTxt(t[0]) ? `<br><small class="nota">${esc(catTxt(t[0]))}</small>` : ''}</td><td>${esc(t[2])}</td><td class="n">${fmt(c[1])}</td><td class="n">${c[3] < 3 ? pesoTxt(c[2] || 0) : ''}</td><td>${fuenteTag(GR.fuentes[c[3]])}</td></tr>`).join('')}</tbody></table></div>
    ${filas.length > 400 ? `<p class="nota">Se muestran las 400 con más peso de ${fmt(filas.length)}.</p>` : ''}</div>`;
  if (!dlg.open) { try { dlg.showModal(); } catch (er) { dlg.setAttribute('open', ''); } }
}

// la ficha de un temario: añade cómo se examina, qué leyes pesan más y los afines por peso
const abrirTemBase = abrirTem;
abrirTem = async function (i, cmp) {
  await abrirTemBase(i, cmp);
  try { await grafo(); } catch (er) { return; }
  const dlg = $('#tem'), t = TM.t[i], id = t[0], conv = id.split('#')[0], box = dlg.querySelector('.in');
  if (!box) return;
  const ex = GR.ex[conv] || [];
  const leyes = [];
  for (let k = 0; k < GR.n.length; k++) { const x = GR.n[k]; for (const c of x[6]) if (c[0] === id) leyes.push([k, c]); }
  leyes.sort((a, b) => ((b[1][2] ?? -1) - (a[1][2] ?? -1)) || b[1][1] - a[1][1]);
  const P = idxTem(), af = (GR.af[id] || []).filter(a => P.has(a[0]));
  const TIPO = {test: 'Test', desarrollo: 'Desarrollo', practico: 'Práctico', conocimientos: 'Conocimientos', fisica: 'Física', medico: 'Médico', psicotecnico: 'Psicotécnico / entrevista', idioma: 'Idioma', ortografia: 'Ortografía', meritos: 'Méritos', otro: 'Otro'};
  const cub = c => !c ? '' : c === 'todo' ? 'todo el temario' : c.replace('parte:general', 'parte común').replace('parte:especifica', 'parte específica').replace(/^bloques:/, 'bloques ').replace(/^temas:/, 'temas ').replace(/\|/g, ', ');
  dlg.dataset.tem = i;
  const html = `${bloqueDom(id)}<h3>Cómo se examina, según las bases <span class="tag">en revisión</span></h3>
    ${ex.length ? `<div class="scroll"><table class="table"><thead><tr><th>Ejercicio</th><th>Tipo</th><th class="n">Máximo</th><th>Cubre</th><th class="n">Peso en la nota</th></tr></thead><tbody>
    ${ex.map(e => `<tr><td>${esc(e[0])}</td><td>${esc(TIPO[e[1]] || e[1])}</td><td class="n">${e[3] ? 'apto / no apto' : e[2] == null ? '' : fmt(e[2])}</td><td>${esc(cub(e[6]))}${e[7] ? `<br><small class="nota">${esc(e[7].replace(/parte:general/g, 'común').replace(/parte:especifica/g, 'específica').replace(/bloques:/g, 'bloque ').replace(/\|/g, ' · ').replace(/=/g, ': '))} preguntas</small>` : ''}</td><td class="n">${e[4] ? pesoTxt(e[5]) : '<span class="nota">no puntúa</span>'}</td></tr>`).join('')}</tbody></table></div>`
      : '<p class="nota">Aún no hemos leído la estructura del examen de esta convocatoria (hoy solo las del BOE).</p>'}
    <h3>Leyes que pide, por peso en la nota</h3>
    ${leyes.length ? `<div class="scroll"><table class="table"><thead><tr><th>Norma</th><th class="n">Temas</th><th class="n">Peso</th><th>Fuente</th></tr></thead><tbody>
    ${leyes.slice(0, 40).map(([k, c]) => { const x = GR.n[k]; return `<tr><td>${DOM.has(x[0]) ? '<b title="La dominas">✓</b> ' : ''}<a href="#leyes" data-ley="${k}">${esc(x[1])}</a>${x[3] === 0 ? ' <span class="tag f-sin_peso">derogada</span>' : ''}</td><td class="n">${fmt(c[1])}</td><td class="n">${c[3] < 3 ? pesoTxt(c[2] || 0) : ''}</td><td>${fuenteTag(GR.fuentes[c[3]])}</td></tr>`; }).join('')}</tbody></table></div>` : '<p class="nota">Ningún tema cita una norma concreta.</p>'}
    <h3>Si estudias este temario, cuánto llevas de otros</h3>
    ${af.length ? `<div class="scroll"><table class="table"><thead><tr><th>Puesto</th><th>Entidad</th><th class="n">Contenidos comunes</th><th class="n">De su nota, por contenido</th><th class="n">Por leyes</th><th class="n">Por materias</th></tr></thead><tbody>
    ${af.map(a => { const j = P.get(a[0]), u = TM.t[j]; return `<tr><td><a href="#" data-tem="${j}">${esc(nomTem(u))}</a></td><td>${esc(u[2])}<br><small class="nota">${esc(fechaTxt(u[1]))}</small></td><td class="n">${fmt(a[1])}</td><td class="n">${pesoTxt(a[2])}</td><td class="n">${pesoTxt(a[3])}</td><td class="n">${pesoTxt(a[4])}</td></tr>`; }).join('')}</tbody></table></div>
    <p class="nota">Porcentaje de la nota de este temario que cubren los temas que también están en el otro (mismo contenido aunque esté redactado distinto, o las mismas leyes), ponderado por lo que pesa cada tema en el examen.</p>` : '<p class="nota">Sin temarios afines.</p>'}`;
  const viejo = [...box.querySelectorAll('h3')].find(x => /^Oposiciones que comparten temario/.test(x.textContent));
  if (viejo) { const sig = viejo.nextElementSibling; if (sig) sig.remove(); viejo.remove(); }
  const h = [...box.querySelectorAll('h3')].find(x => /^Temas/.test(x.textContent));
  if (h) h.insertAdjacentHTML('beforebegin', html); else box.insertAdjacentHTML('beforeend', html);
};

// ---------- lo que domino: leyes que ya llevas estudiadas y lo que te falta de cada temario ----------
const ATAJOS = [['Constitución', 'constitucion'], ['Ley 39/2015', 'ley 39/2015'], ['Ley 40/2015', 'ley 40/2015'], ['TREBEP', 'rdleg 5/2015'], ['Igualdad (LO 3/2007)', 'lo 3/2007'], ['Violencia de género (LO 1/2004)', 'lo 1/2004'], ['Transparencia (Ley 19/2013)', 'ley 19/2013'], ['Protección de datos (LO 3/2018)', 'lo 3/2018'], ['RGPD', 'reglamento ue 2016/679'], ['Contratos (Ley 9/2017)', 'ley 9/2017'], ['Prevención de riesgos (Ley 31/1995)', 'ley 31/1995'], ['Régimen local (Ley 7/1985)', 'ley 7/1985'], ['Ley General Presupuestaria', 'ley 47/2003'], ['Subvenciones (Ley 38/2003)', 'ley 38/2003']];
let DOM = new Set(), qDom = '', ordenDom = false;
try { DOM = new Set(JSON.parse(localStorage.getItem('mep-domino') || '[]')); } catch (er) {}
const guardaDom = () => { try { localStorage.setItem('mep-domino', JSON.stringify([...DOM])); } catch (er) {} };
const nombreLey = k => { const i = GR && GR.pos.get(k); return i != null ? GR.n[i][1] : k; };
const cortoLey = k => { const a = ATAJOS.find(x => x[1] === k); if (a) return a[0]; const t = nombreLey(k); return t.length > 60 ? t.slice(0, 57) + '…' : t; };
// parte del temario que ya llevas: cada tema cuenta por la fracción de sus leyes que dominas; los temas sin ley no se cubren
const cacheCob = new Map(); let cacheCobDe = '';
function cobT(id) {
  const firma = [...DOM].sort().join('|'); if (firma !== cacheCobDe) { cacheCob.clear(); cacheCobDe = firma; }
  if (cacheCob.has(id)) return cacheCob.get(id);
  const tt = GR && GR.tt[id]; let r = null;
  if (tt) {
    const [nt, pesoTot, bases, temas] = tt, usa = bases && pesoTot > 0;
    const tot = usa ? pesoTot : 1; let cub = 0, conLey = 0; const falta = new Map();
    for (const [w0, ks] of temas) {
      const w = usa ? (w0 || 0) : 1 / nt; conLey += w;
      const parte = w / ks.length;
      for (const k of ks) { const key = GR.n[k][0]; if (DOM.has(key)) cub += parte; else falta.set(key, (falta.get(key) || 0) + parte); }
    }
    r = {cub: cub / tot, sinLey: Math.max(0, (tot - conLey) / tot), falta: [...falta].map(([k, v]) => [k, v / tot]).sort((a, b) => b[1] - a[1]), bases: usa};
  }
  cacheCob.set(id, r); return r;
}
function panelDomino() {
  const q = norm(qDom).trim(), sug = q.length > 1 && GR ? GR.n.filter(x => !DOM.has(x[0]) && norm(x[0] + ' ' + x[1]).includes(q)).slice(0, 8) : [];
  return `<div class="domino"><h3>Tu categoría</h3>${panelCategoria()}<h3>Lo que domino</h3>
  <p class="nota">Marca las leyes que ya llevas estudiadas y verás qué parte de cada temario tienes hecha y qué te falta, ponderado por lo que pesa cada tema en el examen. Se guarda solo en este navegador.</p>
  <div class="atajos">${ATAJOS.map(([t, k]) => `<button type="button" class="btn${DOM.has(k) ? ' on' : ''}" data-dom="${esc(k)}" aria-pressed="${DOM.has(k)}">${DOM.has(k) ? '✓ ' : ''}${esc(t)}</button>`).join('')}</div>
  ${[...DOM].filter(k => !ATAJOS.some(a => a[1] === k)).length ? `<div class="atajos">${[...DOM].filter(k => !ATAJOS.some(a => a[1] === k)).map(k => `<button type="button" class="btn on" data-dom="${esc(k)}" aria-pressed="true">✓ ${esc(cortoLey(k))}</button>`).join('')}</div>` : ''}
  <div class="filtros-linea"><input id="qdom" type="search" class="form-control" placeholder="Añadir otra ley: estatuto de autonomía, 47/2003…" value="${esc(qDom)}">${DOM.size ? ' <button type="button" class="btn" data-domlimpia>Quitar todas</button>' : ''}</div>
  ${sug.length ? `<div class="atajos">${sug.map(x => `<button type="button" class="btn" data-dom="${esc(x[0])}">+ ${esc(x[1].length > 80 ? x[1].slice(0, 77) + '…' : x[1])}</button>`).join('')}</div>` : ''}</div>`;
}
// categoría laboral (grupo y tipo de personal) de cada temario: filtra temarios y leyes
const GRUPOS_C = [['A1', 'A1'], ['A2', 'A2'], ['B', 'B'], ['C1', 'C1'], ['C2', 'C2'], ['AP', 'AP (antes E)']];
const PERSONAL_C = [['funcionario', 'Funcionario'], ['laboral', 'Laboral'], ['estatutario', 'Estatutario']];
let FGc = new Set(), FPc = new Set();
try { const c = JSON.parse(localStorage.getItem('mep-categoria') || '{}'); FGc = new Set(c.g || []); FPc = new Set(c.p || []); } catch (er) {}
const guardaCat = () => { try { localStorage.setItem('mep-categoria', JSON.stringify({g: [...FGc], p: [...FPc]})); } catch (er) {} };
const hayCat = () => FGc.size || FPc.size;
function pasaCat(id) {
  if (!hayCat()) return true;
  const c = GR && GR.cat && GR.cat[id]; if (!c) return false;
  if (FGc.size && !c[0].split('|').some(x => FGc.has(x))) return false;
  if (FPc.size && !c[1].split('|').some(x => FPc.has(x))) return false;
  return true;
}
const catTxt = id => { const c = GR && GR.cat && GR.cat[id]; if (!c) return ''; return [c[0].replace(/\|/g, ', '), c[1].split('|').filter(Boolean).map(x => (PERSONAL_C.find(p => p[0] === x) || [x, x])[1].toLowerCase()).join(', ')].filter(Boolean).join(' · '); };
function panelCategoria() {
  if (!GR || !GR.cat) return '';
  const n = hayCat() && TM ? TM.t.filter(t => pasaCat(t[0])).length : 0;
  return `<div class="categoria"><span class="cat-et">Grupo</span>${GRUPOS_C.map(([k, t]) => `<button type="button" class="btn${FGc.has(k) ? ' on' : ''}" data-catg="${k}" aria-pressed="${FGc.has(k)}">${esc(t)}</button>`).join('')}
  <span class="cat-et">Personal</span>${PERSONAL_C.map(([k, t]) => `<button type="button" class="btn${FPc.has(k) ? ' on' : ''}" data-catp="${k}" aria-pressed="${FPc.has(k)}">${esc(t)}</button>`).join('')}
  ${hayCat() ? `<button type="button" class="btn-txt" data-catlimpia>Quitar filtro</button><p class="nota">${fmt(n)} de ${fmt(TM ? TM.t.length : 0)} temarios son de esa categoría. Los temarios cuyo grupo o tipo de personal no conocemos se ocultan al filtrar.</p>` : '<p class="nota">Elige tu grupo o tipo de personal para ver solo esos temarios y las leyes que piden.</p>'}</div>`;
}
function celdaDom(id) {
  const c = cobT(id); if (!c) return '';
  return `<div class="dom-barra" title="Llevas ${pesoTxt(c.cub)} del temario${c.bases ? ' (ponderado por el examen)' : ''}"><i style="width:${(100 * c.cub).toFixed(1)}%"></i></div><small class="nota">llevas ${pesoTxt(c.cub)}</small>`;
}
function bloqueDom(id) {
  if (!DOM.size) return '';
  const c = cobT(id); if (!c) return '';
  const pend = c.falta.slice(0, 15);
  return `<h3>Lo que llevas y lo que te falta</h3>
  <div class="dom-res"><div class="dom-barra grande"><i style="width:${(100 * c.cub).toFixed(1)}%"></i></div>
  <p>Con lo que dominas cubres el <b>${pesoTxt(c.cub)}</b> de este temario${c.bases ? ', según el peso de cada tema en el examen' : ' (sin bases leídas: todos los temas pesan igual)'}. Te falta un ${pesoTxt(Math.max(0, 1 - c.cub - c.sinLey))} en otras leyes y un ${pesoTxt(c.sinLey)} en temas que no citan ninguna ley (contenido propio del puesto).</p></div>
  ${pend.length ? `<div class="scroll"><table class="table"><thead><tr><th>Te falta</th><th class="n">Parte del temario</th><th></th></tr></thead><tbody>
  ${pend.map(([k, v]) => `<tr><td><a href="#leyes" data-ley="${GR.pos.get(k)}">${esc(nombreLey(k))}</a></td><td class="n">${pesoTxt(v)}</td><td><button class="btn-txt" type="button" data-dom="${esc(k)}">Ya la domino</button></td></tr>`).join('')}</tbody></table></div>` : ''}`;
}
document.addEventListener('click', e => {
  const t = e.target;
  const d = t.closest('[data-dom]'); if (d) { e.preventDefault(); const k = d.dataset.dom; DOM.has(k) ? DOM.delete(k) : DOM.add(k); guardaDom(); repintaDom(); return; }
  if (t.closest('[data-domlimpia]')) { DOM.clear(); guardaDom(); repintaDom(); return; }
  const cg = t.closest('[data-catg]'); if (cg) { const k = cg.dataset.catg; FGc.has(k) ? FGc.delete(k) : FGc.add(k); guardaCat(); pagTem = 0; pagLey = 0; repintaDom(); return; }
  const cp = t.closest('[data-catp]'); if (cp) { const k = cp.dataset.catp; FPc.has(k) ? FPc.delete(k) : FPc.add(k); guardaCat(); pagTem = 0; pagLey = 0; repintaDom(); return; }
  if (t.closest('[data-catlimpia]')) { FGc.clear(); FPc.clear(); guardaCat(); pagTem = 0; pagLey = 0; repintaDom(); return; }
  if (t.closest('[data-domorden]')) { ordenDom = !ordenDom; pagTem = 0; vTemarios(); }
});
function repintaDom() {
  const dlg = $('#tem');
  if (dlg.open && dlg.dataset.tem) abrirTem(+dlg.dataset.tem);
  if (vista === 'temarios') vTemarios(); else if (vista === 'leyes') vLeyes();
}
$('.main').addEventListener('input', e => { if (e.target.id === 'qdom') { clearTimeout(panelDomino.t); panelDomino.t = setTimeout(() => { qDom = e.target.value; (vista === 'leyes' ? vLeyes() : vTemarios()).then(() => { const q = $('#qdom'); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }); }, 250); } });

VISTAS.leyes = vLeyes;
$('.main').addEventListener('click', e => {
  const t = e.target;
  const l = t.closest('[data-ley]'); if (l) { e.preventDefault(); abrirLey(+l.dataset.ley); return; }
  const p = t.closest('[data-lpag]'); if (p) { pagLey += +p.dataset.lpag; vLeyes(); scrollTo(0, 0); }
});
$('#tem').addEventListener('click', e => { const l = e.target.closest('[data-ley]'); if (l) { e.preventDefault(); abrirLey(+l.dataset.ley); } });
$('.main').addEventListener('input', e => { if (e.target.id === 'ql') { clearTimeout(vLeyes.t); vLeyes.t = setTimeout(() => { qLey = e.target.value; pagLey = 0; vLeyes().then(() => { const q = $('#ql'); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }); }, 250); } });

cargar();
}
