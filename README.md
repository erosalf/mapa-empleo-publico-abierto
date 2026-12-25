# Mapa del empleo público en España: inventario de empleadores

Paso 1 del proyecto: inventario de todas las entidades públicas que pueden ofertar empleo público
(AGE, CCAA, entidades locales, universidades, otras instituciones y su sector público dependiente),
con su tipo y su jerarquía, como base de un grafo de conocimiento.

- `scripts/fetch_sources.sh` descarga las fuentes oficiales (DIR3 e INE).
- `scripts/build_inventory.py` genera `data/` (unidades, empleadores, relaciones, JSON jerárquico y conteos).
- `.github/workflows/inventario.yml` lo ejecuta cada lunes y a demanda, y guarda el resultado en `data/`.

Identificador estable: `es-dir3-<código DIR3>` (los municipios INE: `es-ine-mun-<código INE>`).

## Web de consulta e informes de empleabilidad (`web/`)

Web estática (HTML + JS sin dependencias de compilación). El aspecto usa [Tabler](https://github.com/tabler/tabler) (MIT, `web/vendor/tabler.min.css`, copiado sin cambios) y algunos iconos de [Tabler Icons](https://github.com/tabler/tabler-icons) (MIT) en línea; los gráficos son propios (SVG). Incluye:

- **Panel** (todas las fuentes: BOE, diarios autonómicos, boletines provinciales, CIDO y webs): cifras clave con variación interanual, evolución mensual y gráficos por comunidad/provincia, familia
  profesional, fijo o temporal, fuente, tipo de entidad, grupo, sistema de acceso, turno, tipo de personal, proceso y época del año. Cada barra filtra.
- **Filtros por faceta** (con recuento): comunidad, provincia, ámbito y tipo de entidad, familia profesional, proceso,
  tipo de publicación, sistema, turno, personal, grupo, estabilización, años, nº de plazas, texto libre y entidad
  concreta (con o sin sus dependientes).
- **Alias**: la búsqueda encuentra cada entidad por siglas, nombres comunes, nombres antiguos y órganos internos
  (Policía Nacional, Guardia Civil, AEAT/Hacienda, INEM/SEPE, SAS, UGR…). Lista curada en `referencia/alias.csv`
  (alias, otros nombres, entidad destino y, si es un órgano interno, un patrón para filtrar las publicaciones que lo
  mencionan) y unos 14.000 alias automáticos: siglas entre paréntesis, variantes bilingües, Wikidata, Wikipedia y
  órganos de DIR3. Añadir un alias es añadir una fila al CSV.
- **Entidades**: buscador sobre las 18.968 entidades con ficha (funciones, resumen, web, dónde publica, actividad en el BOE).
- **Publicaciones**: listado con enlace al BOE y exportación CSV.
- **Informe de empleabilidad**: se genera con todos los filtros activos (resumen, evolución, dónde, quién, qué plazas,
  cómo se accede, cuándo, cobertura). Se copia como Markdown, se descarga o se imprime a PDF.
- **Temarios**: temas de cada oposición agrupados por materia, qué oposiciones comparten temario y comparación tema a tema.
- **Cobertura**: qué está y qué falta en los datos.

Para verla en local:

```
python3 scripts/web_datos.py          # genera web/datos/ a partir de data/
python3 scripts/documentos/web.py      # añade web/datos/documentos.json (documentos de cada convocatoria)
python3 scripts/temarios/web.py        # añade web/datos/temarios.json y temas/ (vista Temarios)
python3 -m http.server -d web 8000    # y abre http://localhost:8000
```

`web/datos/` no se guarda en el repositorio (unos 80 MB, sobre todo los textos): se genera con el script. Incluye todas
las fuentes de `data/publicaciones/` (BOE, diarios autonómicos, BOP, CIDO y webs): `pub.b64.txt` lleva los campos
estructurados en columnas binarias codificadas en base64 (unos 10 MB para 400.000 filas) y `textos/` el texto corto y el enlace, por trozos que
la web carga solo cuando los muestra.

Definiciones: «convocatoria de empleo» = publicación de tipo convocatoria que no es provisión de puestos; «plazas» = suma
de las plazas donde consta el número (BOE y CIDO). Un extracto del BOE se marca como repetido cuando cita un boletín que
tenemos y en él hay una convocatoria de la misma entidad en los 18 meses anteriores; por defecto no se cuenta dos veces.
Fijo o temporal, familia profesional y puesto se deducen por palabras clave (castellano, catalán y gallego). Las
universidades sin territorio en DIR3 se ubican por su nombre.

## Datos personales

Los boletines publican nombres y DNI de aspirantes y de personas nombradas. Este repositorio no los guarda: `scripts/privacidad.py`
los quita antes de escribir en `data/` y en las cachés (ramas `cache*`), y donde estaban aparece `[nombre]` o `[DNI]`. El anuncio
completo está en el enlace oficial. Si ves un dato personal que se haya escapado, abre una incidencia **sin copiarlo**, indicando
el fichero y la línea.

## Fuentes y condiciones de uso

Los datos proceden de boletines oficiales y catálogos públicos, y cada fila enlaza a su original, que es el único texto con valor
oficial. Están resumidos y clasificados de forma automática, y pueden tener errores. Ningún organismo respalda este proyecto. Quien los
reutilice debe cumplir las condiciones de cada fuente:

- Basado en datos de la [Agencia Estatal Boletín Oficial del Estado](https://www.boe.es) ([condiciones](https://www.boe.es/informacion/aviso_legal)).
- CIDO, Diputació de Barcelona ([condiciones](https://cido.diba.cat/nota-legal)).
- Información obtenida del Portal de la Junta de Andalucía (BOJA, [condiciones](https://juntadeandalucia.es/informacion/legal.html)).
- Comunidad de Madrid (BOCM), Gobierno de Aragón (BOA) y los demás diarios autonómicos y provinciales de `data/boletines.csv`, con las condiciones de cada web.
- DIR3 e INVENTE (`FUENTES.md`), Wikidata (CC0), Wikipedia (CC BY-SA) y Wikimedia Commons.

La fecha de cada dato es la de su publicación (columna `fecha`); la de la última actualización, la del último cambio del fichero.

El código no tiene todavía una licencia de uso.
