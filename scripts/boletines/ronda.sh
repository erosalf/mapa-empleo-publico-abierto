#!/usr/bin/env bash
# Recoge varios boletines seguidos en una sola tarea (antes, 20 tareas en paralelo: cada una gastaba minutos de GitHub).
# Cada fuente guarda su caché en la rama cache-bol-<fuente>; si una falla, sigue la siguiente.
# Uso: ronda.sh REPO_GIT MINUTOS_POR_FUENTE MINUTOS_EN_TOTAL fuente,fuente...   (SIN_SUBIR=1 no guarda la caché)
set -u
R=$1; MIN=$2; FIN=$(( $(date +%s) + $3 * 60 )); IFS=, read -ra FUENTES <<< "$4"
RAIZ=$PWD; mkdir -p salida/publicaciones
for F in "${FUENTES[@]}"; do
  if [ "$(date +%s)" -ge "$FIN" ]; then echo "$F: sin tiempo, queda para la próxima ronda" | tee "salida/_log_$F.txt"; continue; fi
  rm -rf cache cache-git data/_escritos.txt
  if git clone -q --depth 1 --branch "cache-bol-$F" "$R" cache-git; then
    mv cache-git cache && rm -rf cache/.git
  elif git ls-remote --exit-code --heads "$R" "cache-bol-$F" > /dev/null; then
    echo "$F: no se pudo recuperar la caché; se salta para no pisarla" | tee "salida/_log_$F.txt"; continue
  elif [ $? -eq 2 ]; then
    mkdir -p cache   # la rama no existe: primera carga
  else
    echo "$F: el repositorio no responde; se salta" | tee "salida/_log_$F.txt"; continue
  fi
  QUEDA=$(( FIN - $(date +%s) + 120 ))
  timeout "$QUEDA" python3 -I scripts/boletines_publicaciones.py cache data "$MIN" "$F" 2> >(tee "salida/_log_$F.txt" >&2) \
    && [ -f data/_escritos.txt ] && xargs -r -a data/_escritos.txt cp -t salida/publicaciones/
  [ "$F" = webs ] && [ -f data/webs_empleo.csv ] && cp data/webs_empleo.csv salida/
  [ -n "${SIN_SUBIR:-}" ] && continue
  ( cd cache && git init -q -b "cache-bol-$F" \
    && git config user.name "boletines-bot" && git config user.email "actions@users.noreply.github.com" \
    && git add -A && git commit -qm "Caché $F $(date -u +%F)" && git push -q -f "$R" "cache-bol-$F" ) || echo "$F: no se pudo guardar la caché"
  cd "$RAIZ"
done
rm -rf cache cache-git
