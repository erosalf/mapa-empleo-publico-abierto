#!/usr/bin/env bash
# Hace en un ordenador lo mismo que los workflows de GitHub Actions (para cuando Actions no puede ejecutarse):
#  1) BOE: sumarios, textos, publicaciones y fichas      (workflow fichas-y-publicaciones)
#  2) diarios autonómicos, BOP, CIDO y webs              (workflow boletines-autonomicos-y-provinciales)
#  3) documentos de cada convocatoria, anuncios del año,
#     temarios y listado descargable                      (workflow documentos-de-convocatorias)
# Las cachés se guardan en .cache-local/<rama> (se descargan de sus ramas la primera vez).
# Uso: scripts/local/actualizar.sh [pasos]   pasos: boe,boletines,documentos (por defecto todos)
# Variables: ANIO (2026), MIN_ANUNCIOS (240), HILOS (8), GUARDAR_CACHES=1 para subir las cachés a sus ramas.
set -uo pipefail
cd "$(dirname "$0")/../.."
PASOS=",${1:-boe,boletines,documentos},"
ANIO=${ANIO:-$(date +%Y)}
MIN_ANUNCIOS=${MIN_ANUNCIOS:-240}
HILOS=${HILOS:-8}
R=$(git remote get-url origin)
C=.cache-local
mkdir -p "$C" logs-local

[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q --disable-pip-version-check pypdf openpyxl

cache() {  # cache <rama>: deja la caché de esa rama en $C/<rama>
  local rama=$1 dir="$C/$1"
  if [ ! -d "$dir" ]; then
    if git clone -q --depth 1 --branch "$rama" "$R" "$dir.tmp" 2>/dev/null; then rm -rf "$dir.tmp/.git"; mv "$dir.tmp" "$dir"
    else rm -rf "$dir.tmp"; mkdir -p "$dir"; echo "sin caché previa para $rama" >&2; fi
  fi
  echo "$dir"
}
guardar() {  # guardar <rama>: sube la caché como un único commit (igual que los workflows)
  [ "${GUARDAR_CACHES:-0}" = "1" ] || return 0
  local rama=$1 tmp; tmp=$(mktemp -d)
  cp -R "$C/$rama/." "$tmp/" && (cd "$tmp" && git init -q -b "$rama" && git add -A && git commit -qm "Caché $rama $(date -u +%F) (local)" && git push -q -f "$R" "$rama")
  rm -rf "$tmp"
}

if [[ $PASOS == *,boe,* ]]; then
  echo "== BOE $(date)"
  CB=$(cache cache)
  python3 scripts/boe_sumarios.py "$CB" 2021-01-01 4
  python3 scripts/boe_detalle.py "$CB" 60 4
  python3 scripts/boe_publicaciones.py "$CB" data 2> data/_publicaciones.log; tail -3 data/_publicaciones.log
  python3 scripts/fichas.py "$CB" data 2> data/_fichas.log; tail -3 data/_fichas.log
  guardar cache
fi

if [[ $PASOS == *,boletines,* ]]; then
  echo "== Boletines $(date)"
  FUENTES=${FUENTES:-cido bocyl boa boja bocm doe docm bocan dog dogv boib bon bor bome bop_cordoba bop_badajoz bop_granada bop_coruna bog webs}
  for F in $FUENTES; do cache "cache-bol-$F" >/dev/null; done
  # 4 fuentes a la vez; cada una escribe sus propios ficheros de data/publicaciones
  printf '%s\n' $FUENTES | xargs -P 4 -I{} sh -c 'python3 scripts/boletines_publicaciones.py "'"$C"'/cache-bol-{}" data 120 {} 2> "logs-local/boletin-{}.log"; echo "  {}: $(tail -1 logs-local/boletin-{}.log)"'
  cat logs-local/boletin-*.log > data/_boletines.log
  for F in $FUENTES; do guardar "cache-bol-$F"; done
fi

if [[ $PASOS == *,documentos,* ]]; then
  echo "== Documentos $(date)"
  CD=$(cache cache-docs)
  python3 scripts/documentos/boe.py "$CD" data 100 6
  python3 scripts/documentos/anuncios.py "$CD" data "$ANIO" "$MIN_ANUNCIOS" "$HILOS" 2> >(tee logs-local/anuncios.log >&2)
  python3 scripts/documentos/webs.py "$CD" data 30 8 || true
  python3 scripts/documentos/construir.py "$CD" data 2> data/_documentos.log; cat data/_documentos.log
  python3 scripts/temarios/boe.py "$CD/temarios" data 30 6
  python3 scripts/temarios/analizar.py "$CD/temarios" data "$CD/anuncios" 2>> data/_documentos.log
  python3 scripts/documentos/listado.py data "$ANIO" 2>> data/_documentos.log
  tail -8 data/_documentos.log
  guardar cache-docs
fi
echo "== Fin $(date)"
