#!/usr/bin/env bash
# Descarga las fuentes oficiales del inventario a raw/ (una petición cada vez, con pausa).
set -euo pipefail
OUT="${1:-raw}"; mkdir -p "$OUT"
UA="mapa-empleo-publico/0.1 (inventario de empleadores publicos)"
B="https://administracionelectronica.gob.es/ctt/resources/Soluciones/238/Descargas"
get() { # nombre url
  echo "-> $1"
  curl -fsSL --retry 2 --max-time 300 -A "$UA" -o "$OUT/$1" "$2" || echo "FALLO $1" >> "$OUT/_errores.txt"
  sleep 5
}
get dir3_unidades_age.xlsx   "$B/Listado%20Unidades%20AGE.xlsx?idIniciativa=238&idElemento=2741"
get dir3_unidades_ccaa.xlsx  "$B/Listado%20Unidades%20CCAA.xlsx?idIniciativa=238&idElemento=2742"
get dir3_unidades_eell.xlsx  "$B/Listado%20Unidades%20EELL.xlsx?idIniciativa=238&idElemento=2744"
get dir3_unidades_univ.xlsx  "$B/Listado%20Unidades%20Universidades.xlsx?idIniciativa=238&idElemento=2808"
get dir3_unidades_inst.xlsx  "$B/Listado%20Unidades%20Institucionales.xlsx?idIniciativa=238&idElemento=2810"
get dir3_tipos_entidad.xlsx  "$B/Catalogo%20de%20Tipos%20de%20Entidad%20Publica.xlsx?idIniciativa=238&idElemento=423"
get dir3_tipos_unidad.xlsx   "$B/Catalogo%20de%20Tipos%20de%20Unidad%20Organica.xlsx?idIniciativa=238&idElemento=424"
get dir3_ccaa.xlsx           "$B/Catalogo-de-Comunidades-Autonomas.xlsx"
get dir3_provincias.xlsx     "$B/Catalogo%20de%20Provincias.xlsx?idIniciativa=238&idElemento=427"
get dir3_localidades.xlsx    "$B/Catalogo%20de%20Localidades.xlsx"
# Municipios: el catálogo de localidades de DIR3 usa los códigos INE (el servidor de INE falla la verificación TLS desde GitHub).
( cd "$OUT" && sha256sum *.xlsx > _sha256.txt; date -u +%FT%TZ > _fecha_descarga.txt )
ls -la "$OUT"
