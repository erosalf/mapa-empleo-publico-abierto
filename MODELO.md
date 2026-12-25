# Modelo de datos: fichas de entidad y publicaciones de empleo público

Todo cuelga del identificador estable de la entidad (`uid`, ver `FUENTES.md`).

## `data/fichas.csv`: una fila por entidad

| Campo | Contenido | Origen |
|---|---|---|
| `uid`, `nombre`, `tipo`, `ambito`, `ccaa`, `provincia`, `municipio_ine`, `padre_uid`, `nif` | Identidad y posición en el grafo | Inventario (DIR3 + INVENTE) |
| `funciones` | Qué hace la entidad, según su tipo y su base legal | Texto propio por tipo (`referencia/funciones.csv`) |
| `descripcion_wikidata` | Descripción corta | Wikidata (CC0) |
| `resumen`, `resumen_fuente`, `resumen_licencia` | Primeras frases del artículo de Wikipedia | Wikipedia en español (CC BY-SA 4.0: hay que citar la fuente) |
| `wikidata`, `wikidata_cruce` | Elemento de Wikidata y cómo se cruzó (`wikidata_dir3` por código DIR3, `wikidata_ine` por código de municipio, `wikidata_nombre` por nombre exacto) | Wikidata |
| `web`, `web_fuente` | Web oficial (`wikidata`) o deducida del dominio del correo de DIR3 (`dominio_correo_dir3`, menos fiable) | Wikidata / DIR3 |
| `logo_url`, `logo_tipo`, `logo_pagina`, `logo_licencia`, `logo_licencia_url`, `logo_autor` | Logo (o escudo; en ayuntamientos, el escudo del municipio) con su licencia | Wikidata P154/P94 + Wikimedia Commons |
| `n_publicaciones_boe`, `primera_publicacion_boe`, `ultima_publicacion_boe` | Actividad observada 2021-hoy | `data/publicaciones` |

Los logos se enlazan, no se copian: la web debe mostrar autor y licencia (`logo_licencia`) junto al logo. Los
emblemas oficiales de las administraciones suelen estar en dominio público en Commons, pero no siempre.

## `data/canales.csv`: dónde publica cada entidad

Una fila por entidad y canal (`canal` = id de `data/boletines.csv` o `web`).
- `base = norma`: el canal es obligatorio por su tipo (p. ej., entidades locales: bases en el BOP, extracto en el diario
  autonómico y anuncio en el BOE, art. 6 RD 896/1991). Ver `motivo`.
- `base = observado`: el canal aparece en publicaciones reales (el BOE, o boletines citados en el texto del BOE).
- `n_observadas`: número de publicaciones o citas observadas.
- El sector público instrumental (sociedades, fundaciones, EPE, autoridades portuarias) no está obligado a publicar
  en boletines: su canal principal es su web.

## `data/boletines.csv`

BOE, 19 diarios autonómicos y 50 boletines provinciales (en las comunidades uniprovinciales el diario autonómico hace
de boletín provincial). `alias` sirve para reconocer citas en los textos.

## `data/publicaciones/boe-AAAA.csv`: una fila por disposición de la sección II.B del BOE

| Campo | Contenido |
|---|---|
| `id`, `fecha`, `departamento`, `epigrafe`, `titulo`, `url_html`, `url_pdf` | Datos del sumario del BOE |
| `tipo_acto` | `convocatoria`, `admitidos`, `tribunal`, `resultado`, `nombramiento`, `correccion`, `oferta_empleo`, `otro` (por el título) |
| `proceso` | `ingreso`, `provision_puestos` (concursos y libres designaciones), `docente_universitario`, `otro` |
| `entidad_uid`, `entidad_nombre`, `emparejado`, `organo_texto` | Entidad emisora y método de cruce (`ayuntamiento_exacto`, `organo_exacto`, `subcadena`, `local_parecido`, `servicio_salud`, `departamento`, `*_ambiguo`, `sin_entidad`) |
| `n_plazas`, `plazas`, `sistema`, `turno`, `personal`, `grupos`, `estabilizacion`, `plazo` | Extraídos del texto de la disposición (cuando ya se ha descargado) |
| `boletines_citados` | `boletin:número:fecha` citados en el texto (normalmente el BOP o diario autonómico con las bases) |

## `data/documentos/documentos.csv`: documentos oficiales de cada convocatoria

Una fila por convocatoria de ingreso (BOE, `tipo_acto = convocatoria`) y documento. Solo enlaces a fuentes oficiales
(BOE, boletines, sedes y webs de los convocantes): no se copian los ficheros.

| Campo | Contenido |
|---|---|
| `convocatoria` | `id` del BOE de la convocatoria |
| `tipo` | `bases`, `temario`, `solicitud` (inscripción electrónica, modelo, tasa), `web` (web del proceso), `examen`, `plantilla`, `seguimiento` (disposiciones posteriores del BOE), `anterior` (convocatoria anterior del mismo cuerpo o puesto y la misma entidad) |
| `titulo`, `url` | Texto y enlace oficial |
| `fuente` | `boe` (texto de la disposición), `boletin_citado` (boletín que cita el anuncio), `web_proceso` (enlace hallado en la web del proceso), `referencia` (`referencia/webs_examenes.csv`) |
| `confianza` | `texto_boe` (está en el texto), `boletin_citado` (se conoce el boletín, número y fecha, pero se enlaza su portada), `anuncio_enlazado` (anuncio concreto del boletín), `enlace_oficial`, `mismo_cuerpo`, `probable` (temario dentro de unas bases de otro boletín, sin comprobar), `pendiente_analizar` |
| `anio` | Año del documento cuando se deduce (exámenes) |

Se publica comprimido (`documentos.csv.gz`). Los exámenes de una web con muchos procesos solo se asocian a una convocatoria si comparten alguna palabra significativa con su puesto.

Cómo se obtiene (workflow `documentos-de-convocatorias`, caché en la rama `cache-docs`):
1. `scripts/documentos/boe.py`: lee el XML de cada convocatoria y de sus actos (admitidos, tribunal, resultados) y extrae
   anexos (programa/temario, modelos de solicitud, bases), boletín donde están las bases, enlaces del texto
   clasificados (inscripción, tasa, web del proceso) y las referencias anteriores/posteriores que el BOE asocia a cada
   disposición. Las convocatorias de los últimos 24 meses se releen cada 30 días para recoger su seguimiento.
2. `scripts/documentos/webs.py`: lee las webs de los procesos (y las páginas oficiales de ejercicios anteriores de
   `referencia/webs_examenes.csv`) y apunta los enlaces a exámenes, plantillas, temarios, bases y solicitudes.
3. `scripts/documentos/construir.py`: une todo y escribe `documentos.csv.gz` y `cobertura.csv`.
4. `scripts/documentos/web.py`: genera `web/datos/documentos.json` para la web (después de `scripts/web_datos.py`).
5. `scripts/documentos/anuncios.py CACHE DATA AÑO`: para las convocatorias del año publicadas fuera del BOE (diarios
   autonómicos, BOP, CIDO, webs) lee el anuncio (HTML o PDF) y, si el anuncio solo enlaza sus documentos, las bases o el
   temario enlazados; detecta bases completas, anexo de temario (con sus temas), modelo de solicitud y enlaces. Caché en
   `cache-docs/anuncios/<boletin>.jsonl`; `construir.py` añade esas convocatorias (confianza `texto_boletin`,
   `extracto_boletin`) y `temarios/analizar.py` sus temas.
6. `scripts/documentos/listado.py DATA AÑO`: `data/documentos/convocatorias-AAAA.csv` y `.xlsx`, una fila por
   convocatoria del año con el mejor enlace de bases, temario y solicitud.

Sin GitHub Actions, `scripts/local/actualizar.sh` hace lo mismo que los tres workflows en un ordenador. Las publicaciones de otros boletines, los documentos y los temarios que ya están en `data/` y que la caché de quien ejecuta no tiene se conservan: así una ejecución en GitHub no borra lo cargado desde un ordenador, ni al revés.

Límites conocidos: en ayuntamientos y diputaciones el BOE solo publica un extracto; las bases y el temario están en el
BOP, que se enlaza por portada hasta que el recolector de boletines provinciales tenga el anuncio concreto. Los
exámenes solo aparecen si el convocante los publica en una web legible (no los publican todos; muchos ayuntamientos
solo en su sede electrónica).

## `data/temarios/` (temas de cada oposición y temarios compartidos)

- `temarios.csv`: un temario por convocatoria y especialidad (las convocatorias con varios programas se separan):
  temario, convocatoria, fecha, entidad_uid, entidad, ambito, ccaa, puesto, especialidad, grupos, personal, n_temas,
  n_temas_distintos, materias (`materia:n|…`), url, puesto_id, puesto_catalogo y puesto_generico (del catálogo de
  puestos, `data/puestos/`, si existe), grupo (grupo de oposiciones afines, vacío si no tiene).
- `temas.csv.gz`: un tema por fila: temario, bloque, n, texto, materia, normas citadas, clave.
- `afinidad.csv`: pares de temarios con temas comunes: temas_comunes, parte_de_a, parte_de_b (solo si una de las
  dos partes llega al 25 %).
- `grupos.csv`: grupos de oposiciones afines (cada par del grupo, enlazado, comparte al menos el 60 % de los temas
  de ambos lados): temarios, entidades, puesto más frecuente, temas comunes a todos.
- `materias.csv`: cuántos temarios incluyen cada materia común (Constitución, Ley 39/2015, TREBEP…).

Dos temas son «el mismo» si tratan la misma materia y la misma norma principal (p. ej. procedimiento administrativo +
Ley 39/2015), o si su texto normalizado coincide. Cómo se obtiene (dentro del workflow `documentos-de-convocatorias`,
caché en `cache-docs/temarios`): `scripts/temarios/boe.py` lee del BOE los temarios publicados en el propio texto y
extrae los temas (`scripts/temarios/temas.py`); `scripts/temarios/analizar.py` calcula materias, afinidad y grupos;
`scripts/temarios/web.py` genera `web/datos/temarios.json` y `web/datos/temas/`.

Temarios externos: los que solo están en las bases que la entidad cuelga en su web (Adif) se escriben a mano en
`referencia/temarios_externos.csv` y sus documentos en `referencia/documentos_externos.csv`. `analizar.py` y
`construir.py` los incluyen; sin la caché, `scripts/temarios/externos.py` los incorpora a `data/temarios/` sin rehacer
el resto.

Límite: solo temarios publicados en el texto del BOE (Estado, universidades, algunas comunidades). Los de
ayuntamientos y diputaciones están en las bases del BOP y aún no se leen.

## `data/cobertura.csv`

Por ámbito y tipo: entidades, con Wikidata, con logo, con resumen, con web, con publicaciones en el BOE.

## Actualización

GitHub Action `fichas-y-publicaciones`: diaria (07:40 UTC) para el BOE; Wikidata los lunes. Los textos del BOE se
descargan de forma incremental (presupuesto de minutos por ejecución), así que la carga de 2021-2026 se completa en
varias ejecuciones. La caché (sumarios, textos analizados, respuestas de Wikidata) vive en la rama `cache`.

## Pendiente (siguientes fuentes)

- Diarios autonómicos y BOP: convocatorias que no llegan al BOE (bolsas, interinos, personal laboral temporal,
  sector público instrumental) y las bases completas.
- Webs de empleo de empresas públicas y fundaciones.
