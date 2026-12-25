# Catálogo de puestos de trabajo del empleo público

Generado por `scripts/puestos.py` a partir de `scripts/puestos_catalogo.py` (el catálogo editable) y de todas las publicaciones de `data/publicaciones/*.csv`.

| Fichero | Contenido |
|---|---|
| `catalogo.csv` | Una fila por puesto, cuerpo, escala o categoría: nombre normalizado, `padre` (jerarquía: p. ej. *Cuerpo General Auxiliar de la AGE* → *Auxiliar administrativo*), familia, ámbito (AGE, justicia, docencia, universidad, sanidad, local, policía, FFAA, autonómico, investigación, general), tipo de personal, grupo/subgrupo TREBEP, titulación de acceso, código CNO-11, norma o catálogo oficial de referencia, cifras 2021-hoy (convocatorias, plazas conocidas, entidades, por año) y denominaciones más frecuentes. |
| `asignaciones.csv.gz` | Publicación → puesto(s): `id` de la publicación, `orden`, `puesto_id`, `denominacion` tal como aparece, `plazas` (si se conocen) y `origen` (plazas, título o epígrafe del BOE). Una publicación puede tener varios puestos. |
| `alias.csv` | Denominaciones reales encontradas para cada puesto (castellano, catalán, gallego, euskera, inglés) con su frecuencia: sirven de alias para la búsqueda. |
| `cno11.csv` | Las 502 ocupaciones de la Clasificación Nacional de Ocupaciones CNO-11 (RD 1591/2010, INE). |
| `sin_asignar.csv` | Denominaciones de convocatorias que aún no encajan, por frecuencia: la lista de trabajo para ampliar el catálogo. |
| `resumen.json` | Cobertura total y por boletín. |

## Cómo se asigna el puesto

1. Se toma el texto que nombra lo convocado: el epígrafe del BOE cuando nombra un cuerpo, los puestos del campo `plazas` (BOE local y CIDO) o, si no hay, la parte del título tras «por la que se convoca…», sin el nombre del órgano convocante.
2. Se normaliza (minúsculas, sin acentos, sin «/a» de género, *l·l* → *ll*) y se prueban los patrones de cada puesto.
3. Gana el puesto con más prioridad (cuerpo o escala concreta > ocupación > denominación genérica como «Técnico superior») y, a igualdad, el texto más largo. Las cifras de un cuerpo cuentan también en su puesto padre.

## Fuentes oficiales de referencia

TREBEP (grupos y subgrupos, art. 76), TRRL (escalas y subescalas locales), RD 128/2018 (habilitación nacional), RD 184/2015 (catálogo homogéneo de categorías del SNS), LOE DA 7ª (cuerpos docentes), LOSU (profesorado universitario), LOPJ (cuerpos de justicia), LO 9/2015 (Policía Nacional), Ley 29/2014 (Guardia Civil), Ley 14/2011 (escalas de los OPI), leyes autonómicas de policías locales y bomberos, y CNO-11.

## Límites conocidos

- BOCM (Comunidad de Madrid) solo trae títulos como «Ofertas de empleo. Convocatoria proceso selectivo», sin el puesto: 21 % de cobertura hasta leer el texto del anuncio.
- Las cifras por cuerpo de la AGE son bajas porque muchas convocatorias del INAP agrupan varios cuerpos bajo un epígrafe genérico.
- Las asignaciones son por patrones de texto, no manuales: hay errores puntuales. `sin_asignar.csv` y `alias.csv` ayudan a revisarlas.
