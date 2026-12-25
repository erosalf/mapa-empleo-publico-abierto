"""Catálogo normalizado de puestos, cuerpos, escalas y categorías del empleo público español.

Cada entrada es un puesto del catálogo. Los campos:
  id          identificador estable (slug)
  nombre      denominación normalizada en castellano
  padre       id del puesto genérico al que pertenece (p. ej. un cuerpo de la AGE dentro de "Auxiliar administrativo")
  familia     familia profesional (mismas claves que la web)
  ambito      age | justicia | docencia | universidad | sanidad | local | policia | ffaa | autonomico | investigacion | general
  personal    funcionario | laboral | estatutario | militar | varios
  grupo       grupo/subgrupo del TREBEP (art. 76 y DT 3ª): A1, A2, B, C1, C2, AP (agrupaciones profesionales); laboral: su equivalente
  titulacion  titulación de acceso habitual
  cno         código CNO-11 (RD 1591/2010) de la ocupación
  fuente      norma o catálogo oficial que define el cuerpo, escala o categoría
  patrones    expresiones regulares sobre el texto normalizado (minúsculas, sin acentos, l·l -> ll, sin "/a" de género),
              en castellano, catalán, gallego, euskera e inglés
  prioridad   0 = denominación genérica (Técnico superior, Personal laboral...), 1 = ocupación, 2 = cuerpo o escala concreta.
              Cuando varios patrones encajan gana la prioridad mayor y, a igualdad, el texto encontrado más largo.

Para añadir un puesto basta con añadir una línea P(...). scripts/puestos.py genera data/puestos/catalogo.csv.
"""

CATALOGO = []

# Titulaciones (TREBEP art. 76)
T_A1 = 'Grado universitario (licenciatura, ingeniería, arquitectura)'
T_A2 = 'Grado universitario (diplomatura, ingeniería técnica, arquitectura técnica)'
T_B = 'Técnico Superior de FP'
T_C1 = 'Bachillerato o Técnico de FP'
T_C2 = 'ESO o Graduado escolar'
T_AP = 'Sin titulación específica'
T_DOC = 'Doctorado'

F_TREBEP = 'RDL 5/2015 TREBEP art. 76'
F_LOCAL = 'RDL 781/1986 TRRL arts. 167-175'
F_HN = 'RD 128/2018 (habilitación nacional)'
F_SNS = 'RD 184/2015 catálogo homogéneo de categorías del SNS; Ley 55/2003 Estatuto Marco'
F_LOE = 'LO 2/2006 de Educación, DA 7ª (cuerpos docentes)'
F_LOSU = 'LO 2/2023 del Sistema Universitario (LOSU)'
F_LOPJ = 'LO 6/1985 del Poder Judicial, libro VI'
F_PN = 'LO 9/2015 de Régimen de Personal de la Policía Nacional'
F_GC = 'Ley 29/2014 de Régimen del Personal de la Guardia Civil'
F_FAS = 'Ley 39/2007 de la Carrera Militar'
F_AGE = 'Ley 30/1984 DA 9ª y normas de creación de cada cuerpo de la AGE'
F_OPI = 'Ley 14/2011 de la Ciencia (escalas de los OPI)'
F_POLLOC = 'Ley autonómica de coordinación de policías locales'
F_CNO = 'CNO-11 (RD 1591/2010)'
F_IIPP = 'LO 1/1979 General Penitenciaria; RD 1201/1981'


def P(id, nombre, familia, ambito, personal, grupo, titulacion, cno, fuente, patrones, padre='', prioridad=1):
    CATALOGO.append(dict(id=id, nombre=nombre, padre=padre, familia=familia, ambito=ambito, personal=personal,
                         grupo=grupo, titulacion=titulacion, cno=cno, fuente=fuente,
                         patrones=patrones if isinstance(patrones, list) else [patrones], prioridad=prioridad))


ADM, SAN, POL, BOM, EDU, SOC, INF, HN, ING, CUL, JUS, OFI, FAS, UNI, INV = (
    'administracion_general', 'sanidad', 'policia_seguridad', 'bomberos_emergencias', 'educacion_infancia',
    'servicios_sociales', 'informatica', 'habilitados_nacionales', 'ingenieria_arquitectura', 'deporte_cultura_turismo',
    'justicia', 'oficios_mantenimiento', 'fuerzas_armadas', 'docencia_universitaria', 'investigacion')

# ---------------------------------------------------------------- Denominaciones genéricas (prioridad 0)
P('tecnico-superior', 'Técnico superior (genérico)', ADM, 'general', 'varios', 'A1', T_A1, '2623', F_TREBEP,
  [r'\btecnic(o|a)? superior', r'\btitulad(o|a)? superior', r'\btitulat superior', r'\bllicenciat', r'\blicenciad', r'\bpersonal de grau superior',
   r'\bcos de titulacio superior', r'\bgrau superior', r'\bgrado superior', r'\btecnic de grau superior', r'\bt4\b', r'\bquadre tecnic',
   r'\bpersonal tecnologo o gestor superior', r'\btitulat universitari', r'\bteknikari goi'], prioridad=0)
P('tecnico-medio', 'Técnico medio (genérico)', ADM, 'general', 'varios', 'A2', T_A2, '2623', F_TREBEP,
  [r'\btecnic(o|a)? mitj', r'\btecnic(o|a)? medi', r'\btitulad(o|a)? medi', r'\bgrado medio', r'\bgrau mitja', r'\bdiplomad', r'\bdiplomat\b',
   r'\bcos de diplomatura', r'\bdiplomados?\b'], prioridad=0)
P('tecnico-especialista', 'Técnico especialista (genérico)', ADM, 'general', 'varios', 'B/C1', T_B, '3129', F_TREBEP,
  [r'\btecnic(o|a)? especialist', r'\btecnic(o|a)? especialitzat', r'\bespecialista\b', r'\bespecialista d.oficis', r'\btechnician\b',
   r'\btecnic(o|a)? de suport', r'\btecnic(o|a)?\b', r'\bpersonal tecnic', r'\btecnicos?\b'], prioridad=0)
P('tecnico-auxiliar', 'Técnico auxiliar (genérico)', ADM, 'general', 'varios', 'C1', T_C1, '3613', F_TREBEP,
  [r'\btecnic(o|a)? auxiliar', r'\bauxiliar tecnic'], prioridad=0)
P('auxiliar-generico', 'Auxiliar (genérico)', ADM, 'general', 'varios', 'C2', T_C2, '4309', F_TREBEP,
  [r'\bauxiliar\b', r'\bauxiliars?\b', r'\bsuport\b', r'\bayudante\b', r'\bajudant\b'], prioridad=0)
P('personal-laboral', 'Personal laboral (sin categoría)', ADM, 'general', 'laboral', '', '', '', F_TREBEP,
  [r'\bpersonal laboral', r'\bpersonal subjecte', r'^personal$'], prioridad=0)
P('directivo', 'Personal directivo', ADM, 'general', 'varios', 'A1', T_A1, '1112', 'RDL 5/2015 TREBEP art. 13',
  [r'\bdirector(a)?\b', r'\bdirectiu', r'\bdirectivo', r'\bgerent', r'\bcap de\b', r'\bjef(e|a) de\b', r'\bjef(e|a) del\b', r'\bresponsable\b',
   r'\bcoordinador', r'\balta direcci', r'\bcap\b', r'\bsubdirector'], prioridad=0)

# ---------------------------------------------------------------- Administración general (genéricos por grupo)
P('subalterno', 'Subalterno / Ordenanza', ADM, 'general', 'varios', 'AP', T_AP, '9431', F_LOCAL,
  [r'\bsubaltern', r'\bordenan[cz]a', r'\bujier', r'\bmozo\b', r'\bagutzil', r'\balguacil', r'\bnotificador', r'\bmenseger', r'\bmensajer', r'\bbidell', r'\bbedel'])
P('conserje', 'Conserje', ADM, 'general', 'varios', 'AP', T_AP, '5833', F_CNO,
  [r'\bconserj', r'\bconserge', r'\bporter(o|a)?\b', r'\bconsergeria'])
P('auxiliar-administrativo', 'Auxiliar administrativo', ADM, 'general', 'varios', 'C2', T_C2, '4309', F_TREBEP,
  [r'\bauxiliar(es)?[ -]*administrati', r'\bauxiliar d.administracio general', r'\bauxiliar de administracion general', r'\bauxiliar de gestio',
   r'\bauxiliar administrativ', r'\baux\.? administrativ', r'\bauxiliar d.oficina', r'\bauxiliar de oficina', r'\badministrari laguntzaile'])
P('age-general-auxiliar', 'Cuerpo General Auxiliar de la Administración del Estado', ADM, 'age', 'funcionario', 'C2', T_C2, '4309', F_AGE,
  [r'cuerpo general auxiliar'], padre='auxiliar-administrativo', prioridad=2)
P('local-auxiliar-ag', 'Auxiliar de Administración General (Administración local)', ADM, 'local', 'funcionario', 'C2', T_C2, '4309', F_LOCAL,
  [r'\bsubescala auxiliar', r'auxiliar de (la )?administracion general', r'auxiliar d.administracio general'], padre='auxiliar-administrativo', prioridad=2)
P('administrativo', 'Administrativo', ADM, 'general', 'varios', 'C1', T_C1, '4309', F_TREBEP,
  [r'\badministrati(u|va|vo|vos)\b', r'\boficial administrati', r'\badministrative\b', r'\badministrative (assistant|support|officer)', r'\badministrativo de administracion general', r'\badministrari\b'])
P('age-general-administrativo', 'Cuerpo General Administrativo de la Administración del Estado', ADM, 'age', 'funcionario', 'C1', T_C1, '4309', F_AGE,
  [r'cuerpo general administrativo'], padre='administrativo', prioridad=2)
P('local-administrativo-ag', 'Administrativo de Administración General (Administración local)', ADM, 'local', 'funcionario', 'C1', T_C1, '4309', F_LOCAL,
  [r'\bsubescala administrativa', r'administrativ(o|a) de (la )?administracion general', r'administratiu d.administracio general'], padre='administrativo', prioridad=2)
P('tecnico-gestion', 'Técnico de gestión', ADM, 'general', 'funcionario', 'A2', T_A2, '2623', F_TREBEP,
  [r'\btecnic(o|a)? (medio )?de gestio', r'\btecnic(o|a)? mitja de gestio', r'\bgestor(a)? administrati', r'\btecnic(o|a)? de gestion administrativa',
   r'\btecnic(o|a)? de gestio administrativa', r'\bgestion de administracion general', r'\btecnic(o|a)? de gestio d.administracio general',
   r'\btecnic(o|a)? de administracion general,? subescala de gestion', r'\bgestor(a)? de processos', r'\bgestor(a)? (academic|economic|de gestio)'])
P('age-gestion-civil', 'Cuerpo de Gestión de la Administración Civil del Estado', ADM, 'age', 'funcionario', 'A2', T_A2, '2623', F_AGE,
  [r'cuerpo de gestion de la administracion civil'], padre='tecnico-gestion', prioridad=2)
P('age-gestion-seg-social', 'Cuerpo de Gestión de la Administración de la Seguridad Social', ADM, 'age', 'funcionario', 'A2', T_A2, '2623', F_AGE,
  [r'cuerpo de gestion de la administracion de la seguridad social'], padre='tecnico-gestion', prioridad=2)
P('age-administrativo-seg-social', 'Cuerpo Administrativo de la Administración de la Seguridad Social', ADM, 'age', 'funcionario', 'C1', T_C1, '4309', F_AGE,
  [r'cuerpo administrativo de la administracion de la seguridad social'], padre='administrativo', prioridad=2)
P('tag', 'Técnico de Administración General (TAG)', ADM, 'local', 'funcionario', 'A1', T_A1, '2623', F_LOCAL,
  [r'\btecnic(o|a)? (superior )?de (la )?administracion general', r'\btecnic(o|a)? (superior )?d.administracio general', r'\btag\b',
   r'\btecnic(o|a)? administracion general', r'\btecnic(o|a)? administracio general', r'\bsubescala tecnica de administracion general'])
P('tae', 'Técnico de Administración Especial (TAE)', ADM, 'local', 'funcionario', 'A1/A2', T_A1, '2623', F_LOCAL,
  [r'\btecnic(o|a)? de (la )?administracion especial', r'\btecnic(o|a)? d.administracio especial', r'\btae\b'], prioridad=0)
P('age-superior-administradores', 'Cuerpo Superior de Administradores Civiles del Estado', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', F_AGE,
  [r'administradores civiles del estado'], padre='tag', prioridad=2)
P('age-superior-tecnicos-seg-social', 'Cuerpo Superior de Técnicos de la Administración de la Seguridad Social', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', F_AGE,
  [r'cuerpo superior de tecnicos de la administracion de la seguridad social'], padre='tag', prioridad=2)
P('age-oa-titulados-superiores', 'Escala de Titulados Superiores / Técnicos Facultativos Superiores de Organismos Autónomos', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', F_AGE,
  [r'escala de titulados superiores de organismos autonomos', r'tecnicos facultativos superiores de organismos autonomos'], padre='tecnico-superior', prioridad=2)
P('age-oa-titulados-medios', 'Escala de Titulados de Escuelas Técnicas de Grado Medio de Organismos Autónomos', ADM, 'age', 'funcionario', 'A2', T_A2, '2469', F_AGE,
  [r'titulados de escuelas tecnicas de grado medio'], padre='tecnico-medio', prioridad=2)
P('recaudador', 'Recaudador / Técnico de recaudación', ADM, 'general', 'varios', 'C1', T_C1, '3621', F_CNO,
  [r'\brecaudac', r'\brecaptac', r'\brecaudador'])
P('contable-economista', 'Economista / Técnico de economía y contabilidad', ADM, 'general', 'varios', 'A1', T_A1, '2810', F_CNO,
  [r'\beconomist', r'\btecnic(o|a)? (superior )?en economia', r'\bcomptab', r'\bcontab', r'\bserveis economics', r'\bgestio economica',
   r'\bgestion economica', r'\btecnic(o|a)? economic', r'\bauditor', r'\bfinancer'])
P('jurista', 'Técnico jurídico / Letrado', ADM, 'general', 'varios', 'A1', T_A1, '2511', F_CNO,
  [r'\b(tecnic(o|a)?|titulad(o|a)|titulat|assessor(a)?|asesor(a)?|facultatiu|especialista|lletrat|letrad(o|a)) (superior |mitja |medio )?(en |de |d.)?(dret|derecho|juridic)', r'\bjurista', r'\bdret\b', r'\bderecho\b', r'\bletrad(o|a)\b', r'\blletrat', r'\babogad', r'\badvocat', r'\bassessor(a)? juridic', r'\basesor(a)? juridic',
   r'\bfacultatiu en dret', r'\blicenciad(o|a) en derecho'])
P('age-abogados-estado', 'Cuerpo de Abogados del Estado', JUS, 'age', 'funcionario', 'A1', T_A1, '2511', F_AGE,
  [r'abogados del estado'], padre='jurista', prioridad=2)
P('age-letrados-seg-social', 'Cuerpo Superior de Letrados de la Administración de la Seguridad Social', JUS, 'age', 'funcionario', 'A1', T_A1, '2511', F_AGE,
  [r'letrados de la administracion de la seguridad social'], padre='jurista', prioridad=2)
P('rrhh', 'Técnico de recursos humanos', ADM, 'general', 'varios', 'A1/A2', T_A1, '2624', F_CNO,
  [r'\btecnic(o|a)? (superior |mitja |medio |de gestion )?(de |en )?(recursos humanos|recursos humans)', r'\bgraduad(o|a) social', r'\bgraduat social', r'\bpersonal i organitzacio', r'\bnomines', r'\bnominas', r'\bgestor(a)? de persones'])
P('contratacion', 'Técnico de contratación y compras', ADM, 'general', 'varios', 'A1/A2', T_A1, '3522', F_CNO,
  [r'\btecnic(o|a)? (superior |mitja |medio )?(de |en )?(la )?(contratacion|contractacio|compres|compras|licitacion)', r'\bpurchasing', r'\bagente de compras', r'\bcompres\b', r'\bcompras\b'])
P('comunicacion', 'Técnico de comunicación / Periodista', CUL, 'general', 'varios', 'A1/A2', T_A1, '2922', F_CNO,
  [r'\bperiodist', r'\bcomunicacio\b', r'\bcomunicacion\b', r'\bpremsa\b', r'\bprensa\b', r'\bredactor', r'\blocutor', r'\bprotocol', r'\bdisseny grafic', r'\bdissenyador', r'\bdisenador(a)? grafic', r'\bdiseno grafico', r'\bfotograf', r'\bcommunications? officer', r'\baudiovisual'])
P('traductor', 'Traductor / Intérprete', CUL, 'general', 'varios', 'A1', T_A1, '2923', F_CNO,
  [r'\btraductor', r'\binterprete', r'\binterpret\b', r'traductores e interpretes'])
P('normalizacion-linguistica', 'Técnico de normalización lingüística', CUL, 'autonomico', 'varios', 'A1/A2', T_A1, '2923', F_CNO,
  [r'normalitzacio linguistica', r'planificacio linguistica', r'normalizacion linguistica', r'\blingu?istic', r'\beuskara teknikari'])
P('estadistico', 'Estadístico', ADM, 'general', 'varios', 'A1', T_A1, '2416', F_CNO,
  [r'\bestadistic', r'superior de estadisticos del estado', r'\bdata scientist', r'\bdata analyst'])
P('age-estadisticos', 'Cuerpo Superior de Estadísticos del Estado', ADM, 'age', 'funcionario', 'A1', T_A1, '2416', F_AGE,
  [r'superior de estadisticos del estado'], padre='estadistico', prioridad=2)
P('age-diplomados-estadistica', 'Cuerpo de Diplomados en Estadística del Estado', ADM, 'age', 'funcionario', 'A2', T_A2, '2416', F_AGE,
  [r'diplomados en estadistica del estado'], padre='estadistico', prioridad=2)
P('recepcionista', 'Recepcionista / Telefonista / Informador', ADM, 'general', 'varios', 'C2/AP', T_C2, '4412', F_CNO,
  [r'\brecepcionist', r'\btelefonist', r'\binformador\b', r'\binformador(a)? tramitador', r'\bagent(e)? d.atencio', r'\batencion (al|a la) ciudadan', r'\batencio a la ciutadania', r'\bteleoperador'])
P('archivero', 'Archivero', CUL, 'general', 'varios', 'A1', T_A1, '2911', F_CNO, [r'\barxiv', r'\barchiv', r'\bdocumentalist'])
P('bibliotecario', 'Bibliotecario', CUL, 'general', 'varios', 'A1/A2', T_A2, '2912', F_CNO, [r'\bbibliotec', r'\bbiblioteka'])
P('auxiliar-biblioteca', 'Auxiliar de biblioteca', CUL, 'general', 'varios', 'C1/C2', T_C1, '4210', F_CNO,
  [r'auxiliar (tecnic(o|a)? )?de biblioteca', r'tecnic(o|a)? auxiliar (de )?biblioteca', r'auxiliar d.arxiu', r'auxiliar de archivo'])
P('age-archiveros', 'Cuerpo Facultativo de Archiveros, Bibliotecarios y Arqueólogos', CUL, 'age', 'funcionario', 'A1', T_A1, '2911', F_AGE,
  [r'facultativo de archiveros', r'archiveros, bibliotecarios y arqueologos'], padre='archivero', prioridad=2)
P('age-ayudantes-archivos', 'Cuerpo de Ayudantes de Archivos, Bibliotecas y Museos', CUL, 'age', 'funcionario', 'A2', T_A2, '2912', F_AGE,
  [r'ayudantes de archivos, bibliotecas y museos'], padre='bibliotecario', prioridad=2)
P('agente-igualdad', 'Agente de igualdad', SOC, 'general', 'varios', 'A2', T_A2, '2825', F_CNO,
  [r'\bagent(e)? d.igualtat', r'\bagente de igualdad', r'\btecnic(o|a)? d.igualtat', r'\btecnic(o|a)? de igualdad'])
P('aedl', 'Agente de empleo y desarrollo local (AEDL)', SOC, 'local', 'varios', 'A2', T_A2, '3533', F_CNO,
  [r'agente de empleo y desarrollo local', r'agent d.ocupacio i desenvolupament local', r'\baedl\b', r'agente de desarrollo local', r'\bdesenvolupament local',
   r'\bdesarrollo local', r'promocio economica', r'promocion economica', r'\btecnic(o|a)? d.ocupacio', r'\btecnic(o|a)? de empleo', r'\borientador(a)? laboral', r'\bocupacio\b'])
P('prevencion-riesgos', 'Técnico de prevención de riesgos laborales', ADM, 'general', 'varios', 'A1/A2', T_A1, '3326', F_CNO,
  [r'prevencio de riscos', r'prevencion de riesgos', r'riscos laborals', r'riesgos laborales', r'seguridad y salud laboral', r'\bsalud laboral'])
P('age-inspectores-trabajo', 'Cuerpo Superior de Inspectores de Trabajo y Seguridad Social', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', F_AGE,
  [r'inspectores de trabajo y seguridad social', r'inspeccion de trabajo y seguridad social'], padre='tecnico-superior', prioridad=2)
P('age-subinspectores-empleo', 'Cuerpo de Subinspectores Laborales (Escalas de Empleo y SS / Seguridad y Salud Laboral)', ADM, 'age', 'funcionario', 'A2', T_A2, '3629', F_AGE,
  [r'subinspectores laborales', r'escala de empleo y seguridad social', r'escala de seguridad y salud laboral'], padre='tecnico-medio', prioridad=2)
P('age-hacienda-inspectores', 'Cuerpo Superior de Inspectores de Hacienda del Estado', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', F_AGE,
  [r'inspectores de hacienda del estado'], padre='tecnico-superior', prioridad=2)
P('age-hacienda-tecnicos', 'Cuerpo Técnico de Hacienda', ADM, 'age', 'funcionario', 'A2', T_A2, '3621', F_AGE,
  [r'cuerpo tecnico de hacienda'], padre='tecnico-gestion', prioridad=2)
P('age-hacienda-agentes', 'Agentes de la Hacienda Pública (AEAT)', ADM, 'age', 'funcionario', 'C1', T_C1, '3621', F_AGE,
  [r'agentes de la hacienda publica', r'cuerpo general administrativo.*hacienda', r'agente de la hacienda', r'vigilancia aduanera'], padre='administrativo', prioridad=2)
P('age-interventores', 'Cuerpo Superior de Interventores y Auditores del Estado', ADM, 'age', 'funcionario', 'A1', T_A1, '2611', F_AGE,
  [r'interventores y auditores del estado', r'interventores y auditores de la administracion de la seguridad social'], padre='contable-economista', prioridad=2)
P('age-gestion-hacienda', 'Cuerpo de Gestión de la Hacienda Pública (Contabilidad / Gestión Catastral)', ADM, 'age', 'funcionario', 'A2', T_A2, '2611', F_AGE,
  [r'gestion de la hacienda publica', r'gestion catastral', r'tecnicos de auditoria y contabilidad'], padre='contable-economista', prioridad=2)
P('age-catastro', 'Cuerpo Superior de Gestión Catastral / Técnicos del Catastro', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', F_AGE,
  [r'superior de gestion catastral'], padre='tecnico-superior', prioridad=2)
P('age-tecnicos-comerciales', 'Cuerpo Superior de Técnicos Comerciales y Economistas del Estado', ADM, 'age', 'funcionario', 'A1', T_A1, '2810', F_AGE,
  [r'tecnicos comerciales y economistas del estado'], padre='contable-economista', prioridad=2)
P('age-diplomados-comerciales', 'Cuerpo de Diplomados Comerciales del Estado', ADM, 'age', 'funcionario', 'A2', T_A2, '2810', F_AGE,
  [r'diplomados comerciales del estado'], padre='contable-economista', prioridad=2)
P('age-actuarios', 'Cuerpo Superior de Actuarios, Estadísticos y Economistas de la Seguridad Social', ADM, 'age', 'funcionario', 'A1', T_A1, '2415', F_AGE,
  [r'superior de actuarios'], padre='estadistico', prioridad=2)
P('age-inspectores-seguros', 'Cuerpo Superior de Inspectores de Seguros del Estado', ADM, 'age', 'funcionario', 'A1', T_A1, '2612', F_AGE,
  [r'inspectores de seguros del estado'], padre='contable-economista', prioridad=2)
P('age-soivre', 'Cuerpos de Inspectores / Ingenieros Técnicos del SOIVRE', ADM, 'age', 'funcionario', 'A1/A2', T_A1, '3629', F_AGE,
  [r'\bsoivre\b'], padre='tecnico-superior', prioridad=2)
P('age-traductores', 'Cuerpo de Traductores e Intérpretes del Estado', CUL, 'age', 'funcionario', 'A1', T_A1, '2923', F_AGE,
  [r'traductores e interpretes del estado'], padre='traductor', prioridad=2)
P('age-diplomatica', 'Carrera Diplomática', ADM, 'age', 'funcionario', 'A1', T_A1, '2623', 'RD 638/2014 Reglamento de la Carrera Diplomática',
  [r'carrera diplomatica'], padre='tecnico-superior', prioridad=2)
P('age-sistemas-superior', 'Cuerpo Superior de Sistemas y Tecnologías de la Información (TIC A1)', INF, 'age', 'funcionario', 'A1', T_A1, '2711', F_AGE,
  [r'superior de sistemas y tecnologias de la informacion'], padre='informatico-superior', prioridad=2)
P('age-sistemas-gestion', 'Cuerpo de Gestión de Sistemas e Informática (TIC A2)', INF, 'age', 'funcionario', 'A2', T_A2, '2712', F_AGE,
  [r'gestion de sistemas e informatica'], padre='informatico-medio', prioridad=2)
P('age-tecnicos-auxiliares-informatica', 'Cuerpo de Técnicos Auxiliares de Informática (TIC C1)', INF, 'age', 'funcionario', 'C1', T_C1, '3811', F_AGE,
  [r'tecnicos auxiliares de informatica'], padre='tecnico-informatica', prioridad=2)

# ---------------------------------------------------------------- Informática
P('informatico-superior', 'Técnico superior de informática / sistemas', INF, 'general', 'varios', 'A1', T_A1, '2711', F_CNO,
  [r'tecnic(o|a)? superior (de |en |d.)?(sistemes|sistemas|informatica|tic)', r'\bsistemes d.informacio', r'\bsistemas de informacion', r'\bsoftware engineer',
   r'\bbioinformatic', r'\banalista\b', r'\bsystem(s)? administrator', r'\b(deep|machine) learning', r'\bdevops', r'\bhpc\b', r'\bdeveloper\b', r'\bdata engineer', r'\binformatic(o|a)? superior', r'\benginyer informatic', r'\bingenier(o|a) informatic', r'\bciberseg', r'\bdata engineer'])
P('informatico-medio', 'Técnico medio de informática', INF, 'general', 'varios', 'A2', T_A2, '2712', F_CNO,
  [r'tecnic(o|a)? (mitja|medio) (de |en |d.)?(informatica|sistemes|sistemas)', r'\banalista programador', r'\bprogramador', r'\btecnic(o|a)? de sistemes', r'\btecnic(o|a)? de sistemas'])
P('tecnico-informatica', 'Técnico / auxiliar de informática', INF, 'general', 'varios', 'C1', T_C1, '3812', F_CNO,
  [r'\binformatic', r'\btecnic(o|a)? auxiliar (de |d.)?informatica', r'\boperador(a)? (de )?informatic', r'\bmicroinformatic', r'\bsuport informatic', r'\bsoporte informatic', r'\btic\b',
   r'\btelecomunicacio', r'\btelecomunicacion'])

# ---------------------------------------------------------------- Habilitación nacional (local)
P('secretario-interventor', 'Secretario-Interventor (habilitación nacional)', HN, 'local', 'funcionario', 'A1', T_A1, '2623', F_HN,
  [r'secretari(o|a)?[ -]+intervent', r'subescala de secretaria-intervencion', r'secretaria-intervencio'])
P('secretario-hn', 'Secretario (habilitación nacional)', HN, 'local', 'funcionario', 'A1', T_A1, '2623', F_HN,
  [r'subescala de secretaria', r'secretaria de (categoria|clase) (de )?entrada', r'secretaria de (categoria|clase) superior', r'\bsecretari(o|a) general del (ple|pleno|ayuntamiento)',
   r'\bsecretari(o|a)? (municipal|de la corporacion|de l.ajuntament|del ayuntamiento)'])
P('interventor-hn', 'Interventor-Tesorero (habilitación nacional)', HN, 'local', 'funcionario', 'A1', T_A1, '2611', F_HN,
  [r'\binterventor', r'\bintervencio\b', r'\bintervencion-tesoreria', r'\btesorer', r'\btresorer'])
P('secretario', 'Secretario / Secretaria de dirección', ADM, 'general', 'varios', 'C1', T_C1, '3613', F_CNO,
  [r'\bsecretari(o|a)? de direcci', r'\bsecretari(o|a)? d.alt carrec', r'\bsecretari(o|a)?\b'], prioridad=0)

# ---------------------------------------------------------------- Ingeniería, arquitectura, ciencias
P('arquitecto', 'Arquitecto', ING, 'general', 'varios', 'A1', T_A1, '2451', F_CNO,
  [r'\barquitect(o|a|e)\b', r'\barquitect(o|a|e) (superior|municipal)', r'\barkitekto\b', r'\btitulat superior arquitecte'])
P('arquitecto-tecnico', 'Arquitecto técnico / Aparejador', ING, 'general', 'varios', 'A2', T_A2, '2481', F_CNO,
  [r'\barquitect(o|a|e) tecnic', r'\baparejador', r'\baparellador', r'\bingenier(o|a) de (la )?edificacion', r'\barkitekto tekniko'])
P('ingeniero-caminos', 'Ingeniero de caminos, canales y puertos', ING, 'general', 'varios', 'A1', T_A1, '2432', F_CNO,
  [r'\bcaminos', r'\bcamins\b', r'ingenieros de caminos'])
P('ingeniero-industrial', 'Ingeniero industrial', ING, 'general', 'varios', 'A1', T_A1, '2431', F_CNO,
  [r'\bingenier(o|a) industrial', r'\benginyer(a)? industrial', r'ingenieros industriales del estado'])
P('ingeniero-agronomo', 'Ingeniero agrónomo / de montes', ING, 'general', 'varios', 'A1', T_A1, '2422', F_CNO,
  [r'\bagronom', r'\bingenier(o|a) de montes', r'\benginyer(a)? de forests', r'\benginyer(a)? de monts', r'ingenieros agronomos del estado', r'ingenieros de montes'])
P('ingeniero-telecom', 'Ingeniero de telecomunicación', ING, 'general', 'varios', 'A1', T_A1, '2443', F_CNO,
  [r'\bingenier(o|a) de telecomunicacion', r'\benginyer(a)? de telecomunicacio'])
P('ingeniero', 'Ingeniero (otras ramas)', ING, 'general', 'varios', 'A1', T_A1, '2439', F_CNO,
  [r'\bingenier(o|a)\b', r'\benginyer(a)?\b', r'\benxenei?r', r'\bresearch engineer', r'\bingeniari', r'ingenieros (navales|aeronauticos|geografos|de minas)'])
P('ingeniero-tecnico-industrial', 'Ingeniero técnico industrial', ING, 'general', 'varios', 'A2', T_A2, '2461', F_CNO,
  [r'\bingenier(o|a) tecnic(o|a) industrial', r'\benginyer(a)? tecnic(a)? industrial', r'\bperit industrial', r'\bperito industrial'])
P('ingeniero-tecnico-obras-publicas', 'Ingeniero técnico de obras públicas', ING, 'general', 'varios', 'A2', T_A2, '2462', F_CNO,
  [r'tecnic(o|a)? de obras publicas', r'tecnic(a)? d.obres publiques', r'ingenieros tecnicos de obras publicas'])
P('ingeniero-tecnico-agricola', 'Ingeniero técnico agrícola / forestal', ING, 'general', 'varios', 'A2', T_A2, '2424', F_CNO,
  [r'tecnic(o|a)? agricola', r'enginyer(a)? tecnic(a)? agricola', r'tecnic(o|a)? forestal', r'enginyer(a)? tecnic(a)? forestal', r'tecnic(a)? agricola'])
P('ingeniero-tecnico', 'Ingeniero técnico (otras ramas)', ING, 'general', 'varios', 'A2', T_A2, '2469', F_CNO,
  [r'\bingenier(o|a) tecnic', r'\benginyer(a)? tecnic', r'\bingenieros tecnicos', r'\bingeniero de grado', r'\btecnic(o|a)? mitja enginyer'])
P('topografo', 'Ingeniero técnico en topografía', ING, 'general', 'varios', 'A2', T_A2, '2483', F_CNO, [r'\btopograf'])
P('delineante', 'Delineante', ING, 'general', 'varios', 'C1', T_B, '3110', F_CNO, [r'\bdelinea', r'\bdelineant', r'\bdibujante'])
P('urbanista', 'Técnico de urbanismo', ING, 'local', 'varios', 'A1/A2', T_A1, '2453', F_CNO, [r'\burbanis', r'\bplanejament', r'\bplaneamiento', r'\bhabitatge\b', r'\bvivienda\b'])
P('tecnico-obras', 'Técnico / encargado de obras', ING, 'local', 'varios', 'C1', T_C1, '3122', F_CNO,
  [r'\bvigilante de obras', r'\binspector(a)? de obras', r'\bzelador(a)? d.obres', r'\bvigilant d.obres', r'\btecnic(o|a)? auxiliar d.obres', r'\btecnic(o|a)? de obras', r'\bencargad(o|a) de obras'])
P('medio-ambiente', 'Técnico de medio ambiente', ING, 'general', 'varios', 'A1/A2', T_A1, '2426', F_CNO,
  [r'\bmedi ambient', r'\bmedio ambiente', r'\bmedioambient', r'\bambientolog', r'\bsostenibilitat', r'\bsostenibilidad', r'\bespais naturals', r'\bespacios naturales'])
P('biologo', 'Biólogo', ING, 'general', 'varios', 'A1', T_A1, '2421', F_CNO, [r'\bbiolog', r'\bbiolech'])
P('quimico', 'Químico', ING, 'general', 'varios', 'A1', T_A1, '2413', F_CNO, [r'\bquimic', r'\bchemist'])
P('geologo', 'Geólogo', ING, 'general', 'varios', 'A1', T_A1, '2414', F_CNO, [r'\bgeolog'])
P('fisico', 'Físico / Astrónomo / Meteorólogo', ING, 'general', 'varios', 'A1', T_A1, '2411', F_CNO,
  [r'\bfisic(o|a)\b', r'\bastronom', r'\bmeteorolog', r'cuerpo de astronomos', r'superior de meteorologos'])
P('tecnico-laboratorio', 'Técnico de laboratorio', ING, 'general', 'varios', 'C1/B', T_B, '3121', F_CNO,
  [r'\blaboratori', r'\blaborator', r'\blab technician', r'\blaboratory technician', r'\btecnic(o|a)? especialista analista'])

# ---------------------------------------------------------------- Agro, forestal, emergencias
P('agente-forestal', 'Agente forestal / medioambiental / rural', BOM, 'autonomico', 'funcionario', 'C1', T_C1, '5993', F_CNO,
  [r'\bagente forestal', r'\bagentes forestales', r'\bagent(s)? rural', r'\bagente medioambiental', r'\bagentes de medio ambiente', r'\bagente de medio ambiente',
   r'\bguarda (forestal|rural|de caza|de pesca|de montes)', r'\bguardes forestals', r'\bagente de proteccion de la naturaleza', r'\bagentes medioambientales', r'\bforest guard'])
P('bombero', 'Bombero', BOM, 'local', 'funcionario', 'C1/C2', T_C1, '5931', 'Ley autonómica de servicios de prevención y extinción de incendios',
  [r'\bbomber', r'\bbombeir', r'\bsuhiltzaile', r'extincion de incendios', r'prevencion y extincion', r'salvamento y extincion'])
P('bombero-conductor', 'Bombero-conductor', BOM, 'local', 'funcionario', 'C2/C1', T_C2, '5931', 'Ley autonómica de servicios de prevención y extinción de incendios',
  [r'\bbomber(o|a)?[ -]+conductor'], padre='bombero', prioridad=2)
P('bombero-forestal', 'Bombero forestal', BOM, 'autonomico', 'varios', 'C2', T_C2, '5932', F_CNO,
  [r'bomber(o|a)? forestal', r'\bbrigadista\b', r'brigadas? (de )?(prevencion|extincion) de incendios forestales', r'\bretén forestal'], padre='bombero', prioridad=2)
P('mando-bomberos', 'Mando de bomberos (sargento, suboficial, oficial)', BOM, 'local', 'funcionario', 'C1/A2', T_C1, '5931', 'Ley autonómica de servicios de prevención y extinción de incendios',
  [r'\b(sargento|cabo|suboficial|oficial|inspector|sargent|caporal) (de |del )?(servicio de )?(bomberos|bombers|extincion)'], padre='bombero', prioridad=2)
P('proteccion-civil', 'Técnico de emergencias / protección civil', BOM, 'general', 'varios', 'C1', T_C1, '5999', F_CNO,
  [r'\bproteccion civil', r'\bproteccio civil', r'\bemergencias\b', r'\bemergencies\b', r'\b112\b', r'\boperador(a)? de (sala|emergencias)'])
P('socorrista', 'Socorrista', BOM, 'local', 'laboral', 'C2/AP', T_C2, '5992', F_CNO, [r'\bsocorrist', r'\bsalvavidas', r'\bbanista'])

# ---------------------------------------------------------------- Policía y seguridad
P('policia-local', 'Policía local (agente)', POL, 'local', 'funcionario', 'C1', T_C1, '5923', F_POLLOC,
  [r'\bpolic(ia|ies)( del cuerpo de (la )?policia)? local', r'\bagent(e|s)? (de (la )?)?(policia local|la policia local)', r'\bagentes? (de (la )?)?policia local',
   r'\bagents? de la policia local', r'\bguardia urbana', r'\bguardia municipal', r'\bagent de la guardia urbana', r'\bpolicia municipal', r'\bpolicia\b(?! nacional| foral| autonomica)',
   r'\bpolicia de barrio', r'\bagentes? de policia\b', r'\bpolizia\b', r'\bpolicia del cuerpo', r'^agent(e|s)?$'])
P('policia-local-oficial', 'Oficial / Cabo de policía local', POL, 'local', 'funcionario', 'C1', T_C1, '3631', F_POLLOC,
  [r'\boficial(a)?( u oficiala)? (del cuerpo )?(de (la )?)?policia', r'\bcabo (de (la )?)?policia', r'\bcaporal (de (la )?)?policia', r'\boficial policia local', r'\bcaporal de la guardia urbana', r'^(cabo|caporal|sargento|sergent)$'],
  padre='policia-local', prioridad=2)
P('policia-local-mando', 'Subinspector / Inspector / Intendente / Comisario de policía local', POL, 'local', 'funcionario', 'A2/A1', T_A2, '3631', F_POLLOC,
  [r'\b(sub)?inspector(a)?( o inspectora)? (del cuerpo )?(de (la )?)?policia', r'\bintendent(e)? (de (la )?)?policia', r'\bcomisari(o|a)? (principal )?(de (la )?)?policia',
   r'\bsergent (de (la )?)?(policia|guardia urbana)', r'\bsargento (de (la )?)?policia', r'\bsubcomisari', r'\bmayor de (la )?policia', r'\bcomisario\b', r'\bintendente\b', r'^(sub)?inspector(a)?$', r'^suboficial$'],
  padre='policia-local', prioridad=2)
P('vigilante-municipal', 'Vigilante municipal / Agente cívico', POL, 'local', 'funcionario', 'C2/AP', T_C2, '5999', F_POLLOC,
  [r'\bvigilant(e)? municipal', r'\bagent(e)? civic', r'\bauxiliar de policia', r'\bagent(e)? d.aparcament', r'\bagente de aparcamiento', r'\bagente de zona azul', r'\bagente de movilidad', r'\bagent de mobilitat', r'\bvigilant\b', r'\bvigilante\b', r'\bguarda\b', r'\bagutzil vigilant'])
P('policia-nacional-basica', 'Policía Nacional, Escala Básica (Policía)', POL, 'age', 'funcionario', 'C1', T_C1, '5921', F_PN,
  [r'escala basica de la policia nacional', r'policia nacional', r'cuerpo nacional de policia', r'direccion general de la policia.*escala basica'])
P('policia-nacional-ejecutiva', 'Policía Nacional, Escala Ejecutiva (Inspector)', POL, 'age', 'funcionario', 'A2', T_A2, '3631', F_PN,
  [r'escala ejecutiva de la policia nacional', r'policia nacional.*escala ejecutiva'], padre='policia-nacional-basica', prioridad=2)
P('guardia-civil', 'Guardia Civil (Escala de Cabos y Guardias)', POL, 'age', 'militar', 'C1', T_C1, '5910', F_GC,
  [r'\bguardia civil', r'escala de cabos y guardias'])
P('guardia-civil-oficiales', 'Guardia Civil, Escala de Oficiales / Suboficiales', POL, 'age', 'militar', 'A1/A2', T_A1, '3632', F_GC,
  [r'guardia civil.*escala de (oficiales|suboficiales)', r'escala de (oficiales|suboficiales) de la guardia civil'], padre='guardia-civil', prioridad=2)
P('mossos', 'Mossos d\'Esquadra (escala básica)', POL, 'autonomico', 'funcionario', 'C1', T_C1, '5922', 'Llei 10/1994 de la Policia de la Generalitat',
  [r'\bmossos? d.esquadra', r'\bcos de mossos'])
P('ertzaintza', 'Ertzaintza (escala básica)', POL, 'autonomico', 'funcionario', 'C1', T_C1, '5922', 'Ley 7/2019 de Policía del País Vasco',
  [r'\bertzain', r'\bpolicia del pais vasco', r'\beuskal polizia'])
P('policia-foral', 'Policía Foral de Navarra', POL, 'autonomico', 'funcionario', 'C1', T_C1, '5922', 'Ley Foral 23/2018 de las Policías de Navarra',
  [r'\bpolicia foral'])
P('policia-canaria', 'Policía Canaria', POL, 'autonomico', 'funcionario', 'C1', T_C1, '5922', 'Ley 2/2008 del Cuerpo General de la Policía Canaria',
  [r'\bpolicia canaria'])
P('instituciones-penitenciarias', 'Ayudantes de Instituciones Penitenciarias', POL, 'age', 'funcionario', 'C1', T_C1, '5991', F_IIPP,
  [r'ayudantes de instituciones penitenciarias', r'instituciones penitenciarias', r'\bpenitenciari', r'\bfuncionari(o|a)? de prisiones', r'\bcos de presons', r'\bpresons\b'])
P('maestro-obras', 'Maestro de obras / Encargado', OFI, 'local', 'varios', 'C1/C2', T_C2, '3202', F_CNO, [r'\bmaestr(o|a) de obras', r'\bmestre d.obres', r'\bmaestro de taller'], padre='peon')
P('ffaa-tropa', 'Tropa y marinería de las Fuerzas Armadas', FAS, 'ffaa', 'militar', 'C2', T_C2, '0020', F_FAS,
  [r'\btropa y marineria', r'\bmilitares de tropa', r'\bsoldado\b'])
P('ffaa-oficiales', 'Oficiales y suboficiales de las Fuerzas Armadas', FAS, 'ffaa', 'militar', 'A1/A2', T_A1, '0011', F_FAS,
  [r'\bfuerzas armadas', r'\bcuerpos? (generales|comunes) de las fuerzas armadas', r'\bacademia general militar', r'\bescala de oficiales', r'\bescala de suboficiales',
   r'\bcuerpo militar de sanidad', r'\bmilitar(es)?\b', r'\bejercito', r'\barmada\b', r'\bcuerpo de musicas militares'])

# ---------------------------------------------------------------- Justicia
P('justicia-carrera-judicial', 'Carrera Judicial y Fiscal (Jueces y Fiscales)', JUS, 'justicia', 'funcionario', 'A1', T_A1, '2513', F_LOPJ,
  [r'carrera judicial', r'carrera fiscal', r'\bjueces\b', r'\bmagistrad', r'\bfiscales\b'])
P('justicia-lajs', 'Cuerpo de Letrados de la Administración de Justicia', JUS, 'justicia', 'funcionario', 'A1', T_A1, '2599', F_LOPJ,
  [r'letrados de la administracion de justicia', r'secretarios judiciales'], padre='jurista', prioridad=2)
P('justicia-gestion', 'Cuerpo de Gestión Procesal y Administrativa', JUS, 'justicia', 'funcionario', 'A2', T_A2, '3612', F_LOPJ,
  [r'gestion procesal'])
P('justicia-tramitacion', 'Cuerpo de Tramitación Procesal y Administrativa', JUS, 'justicia', 'funcionario', 'C1', T_C1, '3612', F_LOPJ,
  [r'tramitacion procesal', r'tramitacio processal'])
P('justicia-auxilio', 'Cuerpo de Auxilio Judicial', JUS, 'justicia', 'funcionario', 'C2', T_C2, '9431', F_LOPJ,
  [r'auxilio judicial', r'auxili judicial'])
P('justicia-medicos-forenses', 'Cuerpo Nacional de Médicos Forenses', JUS, 'justicia', 'funcionario', 'A1', T_A1, '2112', F_LOPJ,
  [r'medicos forenses', r'\bmedic(o|a)? forense', r'\bmetge forense'])
P('justicia-toxicologia', 'Cuerpos del Instituto Nacional de Toxicología y Ciencias Forenses', JUS, 'justicia', 'funcionario', 'A1/C1', T_A1, '3121', F_LOPJ,
  [r'toxicologia y ciencias forenses'])
P('registradores-notarios', 'Notarios y Registradores', JUS, 'justicia', 'funcionario', 'A1', T_A1, '2591', 'Ley Hipotecaria; Ley del Notariado',
  [r'\bregistrador', r'\bnotari(o|a|as|os)\b', r'\boposiciones (al|a) notariado'])

# ---------------------------------------------------------------- Docencia no universitaria
P('maestro', 'Cuerpo de Maestros', EDU, 'docencia', 'funcionario', 'A2', 'Grado en Educación Infantil o Primaria', '2240', F_LOE,
  [r'\bcuerpo de maestros', r'\bmaestr(o|a)s?\b(?! de obras| de taller| armer| de cocina)', r'\bmestres?\b', r'\bcos de mestres', r'\bmestre d.educacio primaria'])
P('maestro-infantil', 'Maestro de educación infantil', EDU, 'docencia', 'varios', 'A2', 'Grado en Educación Infantil', '2251', F_LOE,
  [r'\bmaestr(o|a) (de|en) educacion infantil', r'\bmestre (d.)?(educacio infantil|escola bressol|llar d.infants)', r'\bmestra d.educacio infantil'], padre='maestro', prioridad=2)
P('profesor-secundaria', 'Cuerpo de Profesores de Enseñanza Secundaria', EDU, 'docencia', 'funcionario', 'A1', T_A1 + ' + Máster de profesorado', '2230', F_LOE,
  [r'ensenanza secundaria', r'ensenyament secundari', r'educacio secundaria', r'\bprofesores de secundaria'])
P('profesor-fp', 'Cuerpo de Profesores Especialistas en Sectores Singulares de FP / Técnicos de FP', EDU, 'docencia', 'funcionario', 'A1/A2', T_A2, '2220', F_LOE,
  [r'sectores singulares de formacion profesional', r'profesores tecnicos de formacion profesional', r'formacion profesional ocupacional', r'formacio professional ocupacional',
   r'\bdocent expert de formacio', r'\bformador(a)?\b', r'\bmonitor(a)? de formacio'])
P('profesor-eoi', 'Cuerpo de Profesores de Escuelas Oficiales de Idiomas', EDU, 'docencia', 'funcionario', 'A1', T_A1, '2322', F_LOE,
  [r'escuelas oficiales de idiomas', r'escoles oficials d.idiomes'])
P('profesor-musica', 'Profesor de música y artes escénicas / escuela de música', EDU, 'docencia', 'varios', 'A1/A2', T_A2, '2323', F_LOE,
  [r'musica y artes escenicas', r'\bprofesor(a)? de musica', r'\bprofessor(a)? de musica', r'escola (municipal )?de musica', r'escuela (municipal )?de musica', r'\bconservatori',
   r'\bmusic(o|a)? (d.orquestra|de (la )?banda)', r'\bprofessor music', r'\bbanda municipal', r'\bdirector(a)? de (la )?banda'])
P('profesor-artes-plasticas', 'Profesores de Artes Plásticas y Diseño', EDU, 'docencia', 'funcionario', 'A1/A2', T_A1, '2324', F_LOE,
  [r'artes plasticas y diseno', r'arts plastiques i disseny'])
P('inspector-educacion', 'Cuerpo de Inspectores de Educación', EDU, 'docencia', 'funcionario', 'A1', T_A1, '2321', F_LOE,
  [r'inspectores de educacion', r'inspeccio d.educacio'])
P('educador-infantil', 'Técnico / Educador de educación infantil', EDU, 'general', 'varios', 'C1', 'Técnico Superior en Educación Infantil', '2252', F_CNO,
  [r'\beducador(a)? infantil', r'\btecnic(o|a)? (de |en |d.)?educacio(n)? infantil', r'\beducador(a)? (de |d.)?(la )?(escola bressol|llar d.infants|escuela infantil)',
   r'\beducador(a)? llar', r'\bescola bressol', r'\bllar d.infants', r'\bescuela infantil', r'\bguarderia', r'\bpuericultor', r'\bhaur hezkuntza'])
P('educador', 'Educador (otros ámbitos)', EDU, 'general', 'varios', 'A2/C1', T_A2, '2329', F_CNO,
  [r'\beducador(a)?\b', r'\btecnic(o|a)? (superior |mitja )?(en |d.)?educacio\b', r'\bpedagog', r'\bpsicopedagog', r'\bvetllador', r'\beducacion especial', r'\beducacio especial',
   r'\btutor(a)? d.inici', r'\bprofessor(a)?\b(?! (lector|agregat|associat|titular|substitut|ajudant|catedratic|visitant|emerit|permanent|de l.inefc))', r'\bprofesor(a)?\b(?! (titular|contratad|ayudante|asociad|permanente|sustitut|visitante|emerit))', r'\bprofesorado\b(?! (permanente|contratado|ayudante|titular|de los cuerpos docentes))', r'\bdocente?\b(?! e investigador)'])
P('monitor-tiempo-libre', 'Monitor / Animador sociocultural / Ocio', CUL, 'general', 'varios', 'C2/C1', T_C2, '3724', F_CNO,
  [r'\bmonitor(a)?\b', r'\bmonitor de lleure', r'\bdirector(a)? de lleure', r'\banimador(a)? sociocultural', r'\bdinamitzador', r'\bdinamizador', r'\bludotec', r'\bmonitor(a)? de menjador',
   r'\bmonitor(a)? de comedor', r'\banimador', r'\btecnic(o|a)? de joventut', r'\btecnic(o|a)? de juventud', r'\bjoventut\b', r'\bjuventud\b', r'\binformador(a)? juvenil'])

# ---------------------------------------------------------------- Universidad (PDI)
P('pdi-catedratico', 'Catedrático de Universidad', UNI, 'universidad', 'funcionario', 'A1', T_DOC, '2210', F_LOSU,
  [r'\bcatedratic(o|a)? de universidad', r'\bcatedratic(a)? d.universitat', r'\bcatedratic', r'\bprofessor catedratic'])
P('pdi-titular', 'Profesor Titular de Universidad', UNI, 'universidad', 'funcionario', 'A1', T_DOC, '2210', F_LOSU,
  [r'\bprofesor(a|ado)? titular', r'\bprofessor(a|at)? titular', r'\btitular de universidad', r'\btitular d.universitat'])
P('pdi-cuerpos-docentes', 'Cuerpos docentes universitarios (concurso de acceso)', UNI, 'universidad', 'funcionario', 'A1', T_DOC, '2210', F_LOSU,
  [r'cuerpos (de )?(funcionarios )?docentes universitarios', r'cuerpos de docentes universitarios', r'profesorado de los cuerpos docentes universitarios', r'cossos docents universitaris'], padre='pdi-titular', prioridad=0)
P('pdi-permanente-laboral', 'Profesor Permanente Laboral / Contratado Doctor / Agregado', UNI, 'universidad', 'laboral', 'A1', T_DOC, '2210', F_LOSU,
  [r'\bprofesor(a|ado)? permanente laboral', r'\bprofesor(a|ado)? contratad(o|a) doctor', r'\bprofessor(a|at)? agregat', r'\bprofessor(a)? permanent laboral', r'\bprofessor(a)? agregat permanent',
   r'\bpersonal docente e investigador (contratado|en regimen)', r'\bprofesor(a|ado)? contratad'])
P('pdi-ayudante-doctor', 'Profesor Ayudante Doctor / Lector', UNI, 'universidad', 'laboral', 'A1', T_DOC, '2210', F_LOSU,
  [r'\bayudante doctor', r'\bajudant doctor', r'\bprofessor(a|at)? lector', r'\blector\b', r'\bserra hunter', r'\bmaria goyri'])
P('pdi-asociado', 'Profesor Asociado', UNI, 'universidad', 'laboral', '', T_A1, '2210', F_LOSU,
  [r'\bprofesor(a|ado)? asociad', r'\bprofessor(a|at)? associat'])
P('pdi-sustituto', 'Profesor Sustituto / Visitante', UNI, 'universidad', 'laboral', '', T_A1, '2210', F_LOSU,
  [r'\bprofesor(a|ado)? sustitut', r'\bprofessor(a|at)? substitut', r'\bprofesor(a)? visitante', r'\bprofessor(a)? visitant', r'\bprofessor de l.inefc'])
P('pdi-generico', 'Personal docente e investigador (PDI)', UNI, 'universidad', 'varios', 'A1', T_A1, '2210', F_LOSU,
  [r'\bpersonal docente e investigador', r'\bpersonal docent i investigador', r'\bpdi\b', r'\barea de conocimiento', r'\bambit de coneixement'], prioridad=0)

# ---------------------------------------------------------------- Investigación
P('investigador-predoctoral', 'Investigador predoctoral (en formación)', INV, 'investigacion', 'laboral', '', 'Grado + Máster', '2210', F_OPI,
  [r'\bpredoctoral', r'\binvestigador(a)? en formacio', r'\bphd (student|position|candidate|fellow)', r'\bdoctorand', r'\bfpu\b', r'\bfpi\b', r'\bpersonal investigador en formacion', r'\bmaster student', r'\bundergraduate student'])
P('investigador-postdoctoral', 'Investigador postdoctoral', INV, 'investigacion', 'laboral', '', T_DOC, '2210', F_OPI,
  [r'\bpostdoc', r'\bpost-doc', r'\binvestigador(a)? doctor', r'\bjuan de la cierva', r'\bramon y cajal', r'\bbeatriu de pinos', r'\bresearcher\b', r'\bresearch fellow', r'\bscientist',
   r'\binvestigador(a)? ordinari', r'\binvestigador(a)? novell', r'\bpersonal investigador( doctor)?\b', r'\binvestigador(a)?\b', r'\bpersonal de investigacion', r'\bmd clinical researcher'])
P('opi-investigador-cientifico', 'Escalas científicas de los OPI (Profesor de Investigación, Investigador Científico, Científico Titular)', INV, 'age', 'funcionario', 'A1', T_DOC, '2210', F_OPI,
  [r'profesorado de investigacion', r'personal investigador cientifico', r'cientificos titulares', r'personal cientifico titular', r'investigadores cientificos', r'investigador distinguido'],
  padre='investigador-postdoctoral', prioridad=2)
P('opi-tecnicos', 'Escalas técnicas de los OPI (Técnicos Superiores Especializados, Técnicos Especializados, Ayudantes y Auxiliares de Investigación, Tecnólogos)', INV, 'age', 'funcionario', 'A1/C2', T_A1, '3129', F_OPI,
  [r'organismos publicos de investigacion'], padre='tecnico-investigacion', prioridad=2)
P('tecnico-investigacion', 'Técnico de apoyo a la investigación', INV, 'investigacion', 'laboral', 'varios', T_B, '3129', F_OPI,
  [r'\btecnic(o|a)? de recerca', r'\bresearch (technician|assistant|support)', r'\bajudant (d.)?investiga', r'\bajudant de recerca', r'\bsuport (a la )?recerca', r'\bsuport a un projecte de recerca',
   r'\btecnic(o|a)? de (apoyo a la )?investigacion', r'\blab manager', r'\bdata manager', r'\bstudy coordinator', r'\bclinical research', r'\bresearch nurse', r'\bspecialist technician', r'\bsupport technician',
   r'\bt[1-4]a?\b', r'\bllicenciat de suport', r'\bllicenciat suport recerca', r'\bdata entry', r'\bcoordinador(a)? d.assaigs', r'\btecnologo'])
P('gestor-proyectos', 'Gestor de proyectos (I+D, europeos)', INV, 'investigacion', 'laboral', 'A1/A2', T_A1, '2621', F_CNO,
  [r'\bproject manager', r'\bgestor(a)? de projectes', r'\bgestor(a)? de proyectos', r'\btecnic(o|a)? de projectes', r'\btecnic(o|a)? de proyectos', r'\bproject officer', r'\bgrant'])

# ---------------------------------------------------------------- Sanidad (SNS, RD 184/2015)
P('medico', 'Médico (genérico)', SAN, 'sanidad', 'varios', 'A1', 'Licenciatura/Grado en Medicina', '2112', F_SNS,
  [r'\bmedic(o|a)s?\b', r'\bmetges?\b', r'\bfacultatiu\b', r'\bfacultativ(o|a)\b', r'\bfacultatius\b', r'\bmedikua', r'\bmedico de familia', r'\bmetge de familia', r'\bmetge adjunt', r'\bmedico adjunto'])
P('medico-familia', 'Médico de familia (Atención Primaria)', SAN, 'sanidad', 'estatutario', 'A1', 'Medicina + especialidad MFyC', '2111', F_SNS,
  [r'medicina familiar', r'\bmedic(o|a)s? de familia', r'\bmetges? de familia', r'atencion primaria', r'atencio primaria', r'medic(o|a)? de (equipo de )?atencion primaria'], padre='medico', prioridad=2)
P('pediatra', 'Pediatra', SAN, 'sanidad', 'estatutario', 'A1', 'Medicina + especialidad Pediatría', '2112', F_SNS, [r'\bpediatr'], padre='medico', prioridad=2)
P('fea', 'Facultativo Especialista de Área (FEA)', SAN, 'sanidad', 'estatutario', 'A1', 'Medicina + especialidad MIR', '2112', F_SNS,
  [r'facultativ(o|a)s? especialistas? de area', r'\bfea\b', r'facultatiu especialista', r'metge especialista', r'medico especialista', r'facultativo especialista', r'facultatiu adjunt',
   r'especialista en (anestesi|cardiolog|cirugia|cirurgia|dermatolog|digestiv|endocrin|geriatr|ginecolog|hematolog|medicina interna|nefrolog|neumolog|pneumolog|neurolog|oftalmolog|oncolog|otorrino|psiquiatr|radiodiagnost|reumatolog|traumatolog|urolog|urgencia|medicina intensiva|medicina preventiva|microbiolog|analisis clinicos|anatomia patologica|farmacia hospitalaria|radiofisica|rehabilitacio|medicina del treball|medicina del trabajo)',
   r'\bespecialista a l.(area|institut)', r'especialista en ciencias de la salud', r'jefe de (seccion|servicio) de (anestesi|cardiolog|cirugia|dermatolog|digestiv|endocrin|geriatr|ginecolog|hematolog|medicina|nefrolog|neumolog|neurolog|oftalmolog|oncolog|otorrino|psiquiatr|radiodiagnost|reumatolog|traumatolog|urolog|urgencia|pediatr|microbiolog|analisis|anatomia|farmacia|radiofisica|rehabilitacion|obstetricia)'], padre='medico', prioridad=2)
P('medico-urgencias', 'Médico de urgencias / emergencias', SAN, 'sanidad', 'estatutario', 'A1', 'Medicina', '2112', F_SNS,
  [r'medic(o|a)? (de )?urgencias', r'metge (d.)?urgencies', r'medic(o|a)? de emergencias', r'\bsuap\b', r'\bpac\b'], padre='medico', prioridad=2)
P('medico-inspector', 'Médico inspector / evaluador', SAN, 'sanidad', 'funcionario', 'A1', 'Medicina', '2112', F_SNS,
  [r'medicos? inspector', r'metge avaluador', r'medico evaluador', r'inspeccion sanitaria', r'inspeccio medica', r'inspeccion medica'], padre='medico', prioridad=2)
P('enfermero', 'Enfermero/a', SAN, 'sanidad', 'varios', 'A2', 'Grado en Enfermería', '2121', F_SNS,
  [r'\benfermer(o|a|os|as|ia)\b', r'\binfermer(a|s|es)?\b', r'\benfermeria\b', r'\bdue\b', r'\bate\b', r'\bdiplomad(o|a)? en enfermeria', r'\bdiplomat en infermeria', r'\berizain', r'\bpersonal d.infermeria', r'\bnurse\b'])
P('enfermero-especialista', 'Enfermero especialista (salud mental, pediátrica, familiar, trabajo...)', SAN, 'sanidad', 'estatutario', 'A2', 'Enfermería + especialidad EIR', '2122', F_SNS,
  [r'enfermer(o|a)s? especialista', r'infermer(a)? especialista', r'enfermeria (de )?salud mental', r'enfermeria pediatrica', r'enfermeria familiar', r'enfermeria del trabajo', r'enfermer(o|a) de salud mental'],
  padre='enfermero', prioridad=2)
P('matrona', 'Matrona (Enfermería obstétrico-ginecológica)', SAN, 'sanidad', 'estatutario', 'A2', 'Enfermería + especialidad EIR', '2123', F_SNS,
  [r'\bmatron', r'\bllevador', r'obstetrico-ginecologic', r'\bemagin'])
P('fisioterapeuta', 'Fisioterapeuta', SAN, 'sanidad', 'varios', 'A2', 'Grado en Fisioterapia', '2152', F_SNS, [r'\bfisioterap'])
P('terapeuta-ocupacional', 'Terapeuta ocupacional', SAN, 'sanidad', 'varios', 'A2', 'Grado en Terapia Ocupacional', '2156', F_SNS, [r'terapeuta ocupacional', r'terapia ocupacional'])
P('logopeda', 'Logopeda', SAN, 'sanidad', 'varios', 'A2', 'Grado en Logopedia', '2154', F_SNS, [r'\blogoped'])
P('podologo', 'Podólogo', SAN, 'sanidad', 'varios', 'A2', 'Grado en Podología', '2157', F_SNS, [r'\bpodolog'])
P('optico', 'Óptico-optometrista', SAN, 'sanidad', 'varios', 'A2', 'Grado en Óptica y Optometría', '2155', F_SNS, [r'\boptic(o|a)?[ -]optometrista', r'\boptometr'])
P('dietista', 'Dietista-nutricionista', SAN, 'sanidad', 'varios', 'A2', 'Grado en Nutrición Humana y Dietética', '2153', F_SNS, [r'\bdietist', r'\bnutricionist'])
P('farmaceutico', 'Farmacéutico', SAN, 'sanidad', 'varios', 'A1', 'Grado en Farmacia', '2140', F_SNS,
  [r'\bfarmaceutic', r'\bfarmacia\b', r'cuerpo de farmaceuticos titulares', r'\bfarmacolog'])
P('veterinario', 'Veterinario', SAN, 'general', 'varios', 'A1', 'Grado en Veterinaria', '2130', F_SNS,
  [r'\bveterinari', r'cuerpo nacional veterinario', r'\bespecialitat veterinaria'])
P('odontologo', 'Odontólogo / Estomatólogo', SAN, 'sanidad', 'varios', 'A1', 'Grado en Odontología', '2151', F_SNS, [r'\bodontolog', r'\bestomatolog', r'\bdentist'])
P('psicologo', 'Psicólogo', SOC, 'general', 'varios', 'A1', 'Grado en Psicología', '2823', F_CNO, [r'\bpsicolog', r'\bpsicoleg', r'\bpsychologist', r'\bpsikolog'])
P('psicologo-clinico', 'Psicólogo clínico (PIR)', SAN, 'sanidad', 'estatutario', 'A1', 'Psicología + especialidad PIR', '2823', F_SNS,
  [r'psicolog(o|a)? clinic', r'psicoleg clinic', r'psicologia clinica', r'psicoleg especialista en psicologia clinica'], padre='psicologo', prioridad=2)
P('salud-publica', 'Técnico de salud pública', SAN, 'autonomico', 'funcionario', 'A1/A2', T_A1, '2158', F_SNS,
  [r'salud publica', r'salut publica', r'\bepidemiolog', r'\bsanidad ambiental', r'\bsalut ambiental'])
P('tcae', 'Técnico en Cuidados Auxiliares de Enfermería (TCAE)', SAN, 'sanidad', 'varios', 'C2', 'Técnico en Cuidados Auxiliares de Enfermería', '5611', F_SNS,
  [r'\btcae\b', r'\btcai\b', r'cuidados auxiliares de enfermeria', r'cures auxiliars? d.infermeria', r'\bauxiliar(es)? de enfermeria', r'\bauxiliar(s)? d.infermeria', r'\bauxiliar sanitari',
   r'\btecnic(o|a)? en cures', r'\btecnic(o|a)? cures auxiliar', r'\btecnic(o|a)? de cures'])
P('tecnico-superior-sanitario', 'Técnico Superior Sanitario (laboratorio, radiodiagnóstico, anatomía patológica, documentación...)', SAN, 'sanidad', 'estatutario', 'C1/B', 'Técnico Superior de FP sanitaria', '3329', F_SNS,
  [r'tecnic(o|a)? superior (sanitari|especialista)', r'tecnic(o|a)? especialista (sanitari|de laboratori|en laboratori|en radiodiagnostic|en anatomia|en radioterapia|en medicina nuclear|en documentacion|en higiene bucodental|en dietetica)',
   r'\btecnic(o|a)? (superior )?en imatge', r'\bimagen para el diagnostico', r'\bradiodiagnostic(o)?\b', r'\bradioterapia', r'\banatomia patologica', r'\bhigiene bucodental', r'documentacion sanitaria', r'\btecnic(o|a)? sanitari',
   r'tecnico especialista sanitario', r'\btecnic(o|a)? especialista sanitari'])
P('tecnico-farmacia', 'Técnico en Farmacia', SAN, 'sanidad', 'varios', 'C2', 'Técnico en Farmacia y Parafarmacia', '5621', F_SNS, [r'tecnic(o|a)? (en |de )?farmacia', r'auxiliar de farmacia'])
P('tes', 'Técnico en Emergencias Sanitarias (TES)', SAN, 'sanidad', 'varios', 'C2', 'Técnico en Emergencias Sanitarias', '5622', F_SNS,
  [r'emergencias sanitarias', r'\btes\b', r'tecnic(o|a)? en transport sanitari', r'\bconductor(a)? de ambulancia', r'transporte sanitario'])
P('celador', 'Celador', SAN, 'sanidad', 'estatutario', 'AP', T_AP, '5629', F_SNS, [r'\bcelador', r'\bzelador(a)?\b(?! d.obres)', r'\bportalliter', r'\bcamiller'])
P('auxiliar-administrativo-sanitario', 'Auxiliar administrativo / Grupo auxiliar de la función administrativa (SNS)', SAN, 'sanidad', 'estatutario', 'C2', T_C2, '3614', F_SNS,
  [r'grupo auxiliar de la funcion administrativa', r'auxiliar administratiu (sanitari|assistencial)', r'administratiu assistencial', r'auxiliar administrativo de (instituciones|centros) sanitari'],
  padre='auxiliar-administrativo', prioridad=2)
P('gestion-funcion-administrativa-sns', 'Grupo de Gestión / Técnico de la Función Administrativa (SNS)', SAN, 'sanidad', 'estatutario', 'A1/A2', T_A2, '2623', F_SNS,
  [r'funcion administrativa'], padre='tecnico-gestion', prioridad=2)
P('gerocultor', 'Gerocultor / Auxiliar de geriatría', SOC, 'general', 'varios', 'C2', 'Técnico en Atención a Personas en Situación de Dependencia', '5629', F_CNO,
  [r'\bgerocultor', r'\bgericultor', r'auxiliar de geriatri', r'\bcuidador', r'atencion a personas en situacion de dependencia', r'atencio a la dependencia', r'atencion socio-?sanitaria',
   r'atencio sociosanitaria', r'\bauxiliar de residencia', r'\bpersonal d.atencio directa'])

# ---------------------------------------------------------------- Servicios sociales
P('trabajador-social', 'Trabajador social', SOC, 'general', 'varios', 'A2', 'Grado en Trabajo Social', '2824', F_CNO,
  [r'\btrabajador(a|es|as)? social', r'\btreballador(a)? social', r'\btraballador(a)? social', r'\btrabajo social', r'\btreball social', r'\bgizarte langile', r'\basistente social'])
P('educador-social', 'Educador social', SOC, 'general', 'varios', 'A2', 'Grado en Educación Social', '2824', F_CNO,
  [r'\beducador(a|es|as)? social', r'\beducacio social', r'\beducacion social', r'\bgizarte hezitzaile'])
P('integrador-social', 'Integrador social / Técnico de servicios sociales', SOC, 'general', 'varios', 'C1', 'Técnico Superior en Integración Social', '3713', F_CNO,
  [r'\bintegrador(a)? social', r'\bintegracion social', r'\bintegracio social', r'\bmediador(a)?', r'\btecnic(o|a)? de serveis (socials|a les persones)', r'\bserveis socials', r'\bservicios sociales'])
P('auxiliar-ayuda-domicilio', 'Auxiliar de ayuda a domicilio / Trabajador familiar', SOC, 'local', 'varios', 'C2/AP', T_C2, '5710', F_CNO,
  [r'ayuda a domicilio', r'ayuda en el hogar', r'auxiliar de hogar', r'\btreballador(a)? familiar', r'\btrabajador(a)? familiar', r'\bsad\b', r'\bauxiliar ayuda a domicilio', r'\bauxiliar de ajuda a domicili',
   r'\bajuda a domicili', r'\bauxiliar de la llar'])

# ---------------------------------------------------------------- Cultura, deporte, turismo
P('tecnico-cultura', 'Técnico de cultura / patrimonio / museos', CUL, 'general', 'varios', 'A1/A2', T_A2, '3739', F_CNO,
  [r'\bcultura\b', r'\bpatrimoni', r'\bmuseu', r'\bmuseo', r'\bconservador(a)?', r'\barqueolog', r'\bhistoriador', r'\bguia d.informacio', r'\bgestor(a)? cultural', r'\bteatre\b', r'\bteatro\b', r'\btecnic(o|a)? d.espectacles',
   r'\btecnic(o|a)? de so\b', r'\bsonido\b', r'\bil?luminacio', r'\bauxiliar de sala'])
P('tecnico-deportes', 'Técnico de deportes / Monitor deportivo', CUL, 'local', 'varios', 'A2/C1', T_C1, '3723', F_CNO,
  [r'\bdeport', r'\besport', r'\bactividad fisica', r'\bactivitat fisica', r'\bentrenador', r'\bpiscina', r'\bpolideportiv', r'\bpoliesportiu', r'\binstalaciones deportivas'])
P('tecnico-turismo', 'Técnico / Informador de turismo', CUL, 'general', 'varios', 'A2/C1', T_A2, '2630', F_CNO,
  [r'\bturism', r'\bturisme', r'\bturistic', r'\boficina de turismo', r'\binformador(a)? turistic', r'\bguia turistic', r'\bguia\b'])

# ---------------------------------------------------------------- Oficios, servicios y mantenimiento (local)
P('oficial-oficios', 'Oficial de oficios (1ª/2ª)', OFI, 'local', 'varios', 'C2', T_C2, '7899', F_CNO,
  [r'\boficial(a)?( de)? (1a|2a|1|2|primera|segunda|segona)\b', r'\boficial(a)? d.oficis', r'\boficial(a)? de oficios', r'\boficial(a)? de (servicios|serveis)', r'\boficial(a)?\b',
   r'\bespecialista d.oficis', r'\bpersonal d.oficis', r'\bpersonal de oficios'], prioridad=0)
P('oficial-mantenimiento', 'Oficial de mantenimiento / servicios múltiples', OFI, 'local', 'varios', 'C2', T_C2, '7191', F_CNO,
  [r'\bmanteniment', r'\bmantenimiento', r'\bservicios multiples', r'\bserveis multiples', r'\bpolivalent', r'\bservicios varios', r'\bmantenedor'])
P('albanil', 'Albañil', OFI, 'local', 'varios', 'C2', T_C2, '7121', F_CNO, [r'\balbanil', r'\bpaleta\b', r'\boficial(a)? (de )?(1a |primera )?(de )?(construccio|construccion|obras|obres)\b', r'\bpicapedrer', r'\bcanter(o|a)?\b'])
P('electricista', 'Electricista', OFI, 'local', 'varios', 'C2', T_C2, '7510', F_CNO, [r'\belectricist', r'\belectric(o|a)?\b', r'\belectronic'])
P('fontanero', 'Fontanero', OFI, 'local', 'varios', 'C2', T_C2, '7221', F_CNO, [r'\bfontaner', r'\blampist', r'\bcalefaccio', r'\bclimatitzacio', r'\bclimatizacion'])
P('carpintero', 'Carpintero', OFI, 'local', 'varios', 'C2', T_C2, '7131', F_CNO, [r'\bcarpinter', r'\bebanist', r'\bserrall', r'\bherrer', r'\bsoldador'])
P('pintor', 'Pintor', OFI, 'local', 'varios', 'C2', T_C2, '7231', F_CNO, [r'\bpintor', r'\brotulist'])
P('mecanico', 'Mecánico', OFI, 'local', 'varios', 'C2', T_C2, '7401', F_CNO, [r'\bmecanic', r'\btaller\b'])
P('jardinero', 'Jardinero', OFI, 'local', 'varios', 'C2/AP', T_C2, '6120', F_CNO, [r'\bjardin(e|é)r', r'\bjardineria', r'\bjardiner\b', r'\bparcs i jardins', r'\bparques y jardines', r'\bviverist'])
P('conductor', 'Conductor', OFI, 'local', 'varios', 'C2', T_C2, '8412', F_CNO,
  [r'\bconductor(a|es)?\b', r'\bxofer', r'\bchofer', r'\bmaquinista', r'\bconductor(a)? de (vehiculos|camion|autobus|maquinaria)', r'\boperador(a)? de maquinaria', r'\bgruista', r'\bpalista'])
P('peon', 'Peón / Operario', OFI, 'local', 'varios', 'AP', T_AP, '9602', F_CNO,
  [r'\bpeon(es)?\b', r'\bpeo(ns)?\b', r'\boperari(o|a|s)?\b', r'\bbrigada\b', r'\bpersonal de brigada', r'\bpeon de (la )?brigada', r'\bayudante de oficios', r'\bajudant d.oficis', r'\bcapataz', r'\bencarregat',
   r'\bencargad(o|a)\b', r'\bcap de (colla|brigada)', r'\bpeonaje'])
P('limpieza', 'Limpiador / Personal de limpieza', OFI, 'local', 'varios', 'AP', T_AP, '9210', F_CNO,
  [r'\blimpiador', r'\blimpieza', r'\bnetejador', r'\bneteja\b', r'\bnetegador', r'\bpersonal de neteja', r'\bgarbigune', r'\bgarbitzaile'])
P('limpieza-viaria', 'Peón de limpieza viaria / recogida de residuos', OFI, 'local', 'varios', 'AP', T_AP, '9443', F_CNO,
  [r'limpieza viaria', r'neteja viaria', r'recogida de residuos', r'recollida de residus', r'\bbarrender', r'\bescombr'], padre='limpieza', prioridad=2)
P('cocinero', 'Cocinero / Ayudante de cocina', OFI, 'general', 'varios', 'C2/AP', T_C2, '5110', F_CNO,
  [r'\bcocin', r'\bcuiner', r'\bajudant de cuina', r'\bayudante de cocina', r'\bcamarer', r'\bcambrer', r'\bpinche\b', r'\bserveis de menjador', r'\bpersonal de cocina'])
P('sepulturero', 'Sepulturero / Operario de cementerio', OFI, 'local', 'varios', 'AP', T_AP, '5892', F_CNO, [r'\bsepulturer', r'\bfossor', r'\bcementeri', r'\bpanteoner'])
P('lavanderia', 'Personal de lavandería / costura', OFI, 'general', 'varios', 'AP', T_AP, '8170', F_CNO, [r'\blavander', r'\bbugader', r'\bplanxador', r'\bplanchador', r'\bcostur'])
P('almacen', 'Mozo / Auxiliar de almacén', OFI, 'general', 'varios', 'AP', T_AP, '9811', F_CNO, [r'\balmacen', r'\bmagatzem', r'\bmozo de almacen'])
P('taquillero', 'Taquillero / Cobrador', ADM, 'local', 'varios', 'AP/C2', T_C2, '5500', F_CNO, [r'\btaquiller', r'\bcobrador'])
P('vigilante-seguridad', 'Vigilante de seguridad / Vigilancia de instalaciones', POL, 'general', 'laboral', 'AP', T_C2, '5941', F_CNO,
  [r'\bvigilancia\b', r'\bvigilant de seguretat', r'\bvigilante de seguridad', r'\bseguretat\b', r'\bseguridad\b'], prioridad=0)
P('agricultura', 'Trabajador agrícola / ganadero / pesca', OFI, 'general', 'varios', 'AP/C2', T_C2, '6300', F_CNO,
  [r'\bagricola\b', r'\bagricultur', r'\bganad(e|o)r', r'\bramader', r'\bpastor', r'\bpesca\b', r'\bpescador', r'\bmarinero', r'\bmariner\b', r'\bpatron de embarcacion', r'\bpatro\b'])
P('marina-civil', 'Marina civil / Capitán / Oficial de máquinas', OFI, 'age', 'varios', 'A1/A2', T_A1, '3152', F_AGE,
  [r'marina civil', r'\bcapitan(a)? de (barco|buque)', r'\bpractico de puerto', r'\boficial de maquinas', r'\boficial de puente', r'\bjefe de maquinas'])
P('controlador-aereo', 'Controlador aéreo / Técnico de navegación aérea', OFI, 'general', 'varios', 'A1/A2', T_A1, '3154', F_CNO, [r'controlador(a)? (de )?(transito|trafico)? ?aere', r'navegacion aerea'])

# Inspección sanitaria (AGE)
P('age-inspeccion-sanitaria', 'Cuerpo de Inspección Sanitaria de la Administración de la Seguridad Social', SAN, 'age', 'funcionario', 'A1', T_A1, '2112', F_AGE,
  [r'cuerpo de inspeccion sanitaria'], padre='medico-inspector', prioridad=2)
P('age-sanidad-exterior', 'Cuerpos de Médicos / Farmacéuticos / Veterinarios de Sanidad Nacional y Exterior', SAN, 'age', 'funcionario', 'A1', T_A1, '2112', F_AGE,
  [r'sanidad exterior', r'medicos titulares', r'farmaceuticos titulares', r'cuerpo nacional veterinario'], padre='medico', prioridad=2)
P('age-ingenieros-estado', 'Cuerpos de Ingenieros del Estado (Caminos, Industriales, Agrónomos, Montes, Minas, Navales, Aeronáuticos, Geógrafos)', ING, 'age', 'funcionario', 'A1', T_A1, '2439', F_AGE,
  [r'cuerpo de ingenieros (de caminos|industriales|agronomos|de montes|de minas|navales|aeronauticos|geografos)'], padre='ingeniero', prioridad=2)
P('age-ingenieros-tecnicos-estado', 'Cuerpos de Ingenieros Técnicos del Estado', ING, 'age', 'funcionario', 'A2', T_A2, '2469', F_AGE,
  [r'cuerpo de ingenieros tecnicos'], padre='ingeniero-tecnico', prioridad=2)
P('age-administracion-ss-aux', 'Cuerpo Auxiliar de la Administración de la Seguridad Social', ADM, 'age', 'funcionario', 'C2', T_C2, '4309', F_AGE,
  [r'cuerpo auxiliar de la administracion de la seguridad social'], padre='auxiliar-administrativo', prioridad=2)
P('age-correos', 'Personal de Correos (reparto, atención al cliente, agentes de clasificación)', ADM, 'age', 'laboral', 'C2/AP', T_C2, '4221', 'Convenio colectivo de Correos y Telégrafos',
  [r'\bcorreos y telegrafos', r'\breparto\b', r'\brepartidor', r'agente de clasificacion', r'atencion al cliente'])

# ---------------------------------------------------------------- Añadidos tras revisar las denominaciones sin asignar
P('inspector-tributos', 'Inspector / Técnico / Agente tributario (Haciendas autonómicas y locales)', ADM, 'autonomico', 'funcionario', 'A1/A2/C1', T_A1, '3621', F_TREBEP,
  [r'\binspector(a)? (de )?tributs', r'\binspector(a)? (de )?tributos', r'\bagente tributari', r'\bagent tributari', r'\btecnic(o|a)? tributari', r'\btecnic(o|a)? de hacienda',
   r'\bgestion tributaria', r'\bgestio tributaria', r'\binspeccion (de )?(tributos|fiscal)', r'\binspeccio tributaria'], padre='tecnico-superior', prioridad=1)
P('pas-universidad', 'Personal técnico, de gestión y de administración y servicios (PTGAS / PAS)', ADM, 'universidad', 'varios', '', '', '4309', F_LOSU,
  [r'\bptgas\b', r'\bpas (laboral|funcionari)', r'\bpersonal de administracion y servicios', r'\bpersonal d.administracio i serveis', r'\bpersonal tecnico, de gestion y de administracion'], prioridad=0)
P('personal-proyectos-investigacion', 'Personal contratado con cargo a proyectos de investigación', INV, 'investigacion', 'laboral', '', '', '2210', F_OPI,
  [r'(a |con )?cargo (de |a )?(varias |diversas |diversos |varios |un |una |los |las )?(lineas|linea|proyectos|proyecto|programas|programa|contratos|convenios) de investigaci',
   r'\bcontrato laboral a cargo', r'\bproyectos? de investigacion'], padre='tecnico-investigacion', prioridad=0)
P('csn', 'Cuerpo de Seguridad Nuclear y Protección Radiológica (CSN)', ING, 'age', 'funcionario', 'A1/A2', T_A1, '2439', 'Ley 15/1980 de creación del CSN',
  [r'seguridad nuclear y proteccion radiologica'], padre='ingeniero', prioridad=2)
P('comercial', 'Agente comercial / Atención al cliente', ADM, 'general', 'laboral', 'C2', T_C2, '3510', F_CNO,
  [r'\bagent(e)? comercial', r'\bcomercial\b', r'\bproduct manager', r'\bmarketing', r'\bventas\b', r'\bvendes\b'])
