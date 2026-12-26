#!/usr/bin/env bash
# Prepara en SALIDA el paquete diario que descarga buscaopo.es: convocatorias, copias repetidas, títulos en castellano, documentos y fechas (JSONL en gzip)
# y manifiesto.json con la fecha, las cifras y la huella SHA-256 de cada fichero. No contiene claves ni direcciones.
# Uso: construir.sh CACHE_DOCS SALIDA      DIAS_NUEVAS (45) y DIAS_DOCUMENTOS (365): cuántos días atrás se miran
# EXIGE_PRIVACIDAD=1: se niega a terminar si falta el filtro de datos personales (scripts/privacidad.py)
set -euo pipefail
cd "$(dirname "$0")/../.."
CACHE=$1; SALIDA=$2; mkdir -p "$SALIDA"
hace() { date -u -d "$1 days ago" +%F; }
if [ -z "${SIN_REGENERAR:-}" ]; then   # SIN_REGENERAR=1: usa el data/puestos y el web/datos que ya hay
  python3 -I scripts/puestos.py
  python3 -I scripts/web_datos.py
fi
python3 -I scripts/paquete/convocatorias.py data "$(hace "${DIAS_NUEVAS:-45}")" "$SALIDA/convocatorias.jsonl"
python3 -I scripts/paquete/documentos.py data "$(hace "${DIAS_DOCUMENTOS:-365}")" "$SALIDA/documentos.jsonl"
python3 -I scripts/paquete/fechas.py "$CACHE" data 2025-12-05 "$SALIDA/fechas.jsonl"
python3 -I - "$SALIDA" "${EXIGE_PRIVACIDAD:-0}" <<'PY'
import csv, datetime as dt, glob, gzip, hashlib, json, sys
from pathlib import Path
S = Path(sys.argv[1])
hoy = dt.date.today().isoformat()
ultima = {}
for f in glob.glob("data/publicaciones/*.csv"):
    with open(f, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if ultima.get(r["boletin"], "") < r["fecha"] <= hoy:
                ultima[r["boletin"]] = r["fecha"]
limpia = None
if Path("scripts/privacidad.py").exists():   # en el repositorio público: sin nombres de aspirantes, DNI ni correos
    sys.path.insert(0, "scripts")
    from privacidad import limpia_obj as limpia
elif len(sys.argv) > 2 and sys.argv[2] == "1":
    sys.exit("Falta scripts/privacidad.py: no se publica el paquete")
m = {"version": 1, "generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ficheros": {}, "ultima_fecha": ultima}
for nombre in ("convocatorias", "repetidas", "castellano", "documentos", "fechas"):
    b = (S / f"{nombre}.jsonl").read_bytes()
    if limpia:
        # los enlaces e id salen ya limpios de data/ y son la clave con la que empareja la web: no se vuelven a tocar
        filas = [json.loads(l) for l in b.decode("utf-8").split("\n") if l]
        b = "".join(json.dumps({**limpia(x), **{k: x[k] for k in ("i", "id", "u", "url", "por", "sustituye") if k in x}}, ensure_ascii=False) + "\n"
                    for x in filas).encode("utf-8")
    z = gzip.compress(b, 9, mtime=0)
    (S / f"{nombre}.jsonl.gz").write_bytes(z)
    (S / f"{nombre}.jsonl").unlink()
    m["ficheros"][f"{nombre}.jsonl.gz"] = {"lineas": b.count(b"\n"), "bytes": len(z), "sha256": hashlib.sha256(z).hexdigest()}
(S / "manifiesto.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(m, ensure_ascii=False, indent=1))
PY
