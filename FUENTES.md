# Inventario de empleadores públicos: fuentes, criterios, huecos y actualización

## Fuentes

| Fuente | Qué aporta | Cómo se obtiene |
|---|---|---|
| **DIR3** (Directorio Común de Unidades Orgánicas, Ministerio para la Transformación Digital y de la Función Pública) | Unidades orgánicas de AGE, CCAA, entidades locales, universidades y otras instituciones, con jerarquía (unidad superior y raíz), tipo de entidad, marca de entidad de derecho público y NIF. Catálogos de CCAA, provincias y localidades (códigos INE). | XLSX públicos en `administracionelectronica.gob.es/ctt/resources/Soluciones/238/Descargas/` (`scripts/fetch_sources.sh`). |
| **INVENTE** (Inventario de Entes del Sector Público, IGAE / Hacienda) | Entes del sector público institucional estatal, autonómico y local: sociedades, fundaciones, consorcios, organismos, con forma jurídica, NIF y, si lo tiene, código DIR3. Cubre entes que no están en DIR3. | API REST pública `https://www.pap.hacienda.gob.es/Invente2/api` (`scripts/fetch_invente.py`; especificación en `data/_invente/api.yaml`). Se usa `EntidadesSPI_ConFiltros` sin filtro (las llamadas con `ambito` las bloquea el cortafuegos). El campo `codigoOrigen` codifica la administración: `CCPPMMM…` (CCAA en código DGCL, provincia y municipio INE) o letras para el Estado. |

Las descargas originales de cada ejecución se guardan en la rama `fuentes` del repositorio, con su sha256 y fecha.

## Qué cuenta como «empleador»

DIR3 lista unas 74.000 unidades orgánicas, pero la mayoría son órganos internos (subdirecciones, áreas, delegaciones, centros educativos) que no contratan por sí mismos. Una unidad pasa al inventario de empleadores si cumple uno de estos criterios (columna `criterio`):

- `raiz`: es la cabeza de una administración (ministerio, comunidad autónoma, ayuntamiento, diputación, universidad, institución…).
- `entidad_derecho_publico`: DIR3 la marca como raíz de una entidad de derecho público (con NIF distinto del de su administración, o con nombre de ente).
- `nif_persona_juridica`: tiene NIF propio de persona jurídica distinta de su administración (sociedad A/B, fundación G, corporación local P, etc.).
- `nif_organismo_publico`: NIF de organismo público (Q) distinto del de su superior, con tipo o nombre de organismo.
- `invente`: ente que solo aparece en INVENTE.

Se excluyen órganos con NIF propio que no son empleadores: centros educativos, grupos políticos municipales, congregaciones religiosas (NIF R).

## Identificadores

- `es-dir3-<código DIR3>` para entes presentes en DIR3 (estable mientras DIR3 no recodifique la unidad).
- `es-invente-<código INVENTE>` para entes que solo están en INVENTE.
- `es-ine-ccaa-<cc>`, `es-ine-prov-<pp>`, `es-ine-mun-<ppmmm>` para el territorio.

## Ficheros (`data/`)

- `empleadores.csv`: una fila por empleador, con tipo normalizado, NIF, padre (`padre_uid`), CCAA, provincia y municipio.
- `relaciones.csv`: aristas `depende_de` (orgánica) y `ubicado_en` (territorial).
- `territorio.csv`: CCAA, provincias y municipios.
- `empleadores.json`: los mismos empleadores en árbol de dependencia por ámbito.
- `conteos.csv`: recuento por ámbito y tipo.
- `unidades.csv.gz`: todas las unidades DIR3 (capa completa, para el grafo detallado).

## Huecos conocidos

- La dependencia de los entes que solo están en INVENTE no viene en su API. Se deduce de `codigoOrigen`: los locales se cuelgan de su ayuntamiento y los autonómicos de su comunidad; los estatales y los de ámbito provincial quedan sin padre (solo territorio).
- Se omiten las filiales en el extranjero (NIF no español) y los fondos sin personalidad jurídica. La «estructura de dominio» de INVENTE (quién participa en quién y en qué %) solo está en su web.
- DIR3 conserva algunos ministerios de estructuras anteriores como vigentes (por ejemplo, dos de Transportes); no se eliminan para no perder unidades colgadas de ellos.
- El tipo `tipo_dir3` se hereda de la raíz en muchas unidades; por eso el tipo normalizado (`tipo`) se decide por nombre, NIF y tipo propio, en ese orden. Puede haber errores puntuales.
- Las comunidades de regantes y sindicatos de riego aparecen en DIR3 como corporaciones de derecho público; se marcan con su propio tipo (`comunidad_regantes`) para poder filtrarlas.
- Las universidades privadas y las entidades privadas concertadas no están (no son empleo público).
- La descarga directa del INE falla la verificación TLS desde GitHub; los municipios salen del catálogo de localidades de DIR3, que usa los códigos INE.

## Actualización

La GitHub Action `inventario` se ejecuta cada lunes a las 04:17 UTC (y a mano desde la pestaña Actions): descarga DIR3 e INVENTE, regenera `data/` y lo publica en `main` si hay cambios. DIR3 se actualiza aproximadamente cada mes e INVENTE a diario.
