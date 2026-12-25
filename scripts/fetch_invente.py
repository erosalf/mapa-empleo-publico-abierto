#!/usr/bin/env python3
"""Descarga el inventario INVENTE (IGAE) desde su API REST pública a RAW_DIR/invente_*.json.

API documentada en data/_invente/api.yaml (base https://www.pap.hacienda.gob.es/Invente2/api).
"""
import json, sys, time, urllib.request
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "raw"); OUT.mkdir(parents=True, exist_ok=True)
B = "https://www.pap.hacienda.gob.es/Invente2/api/"
UA = "mapa-empleo-publico/0.1 (inventario de empleadores publicos)"


def xml_records(txt):
    """Convierte una respuesta XML en lista de registros {etiqueta: texto} (elementos hoja)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(txt)
    strip = lambda t: t.split("}", 1)[-1]
    recs = []
    for el in root.iter():
        kids = list(el)
        if kids and all(len(k) == 0 for k in kids):
            recs.append({strip(k.tag): (k.text or "").strip() for k in kids})
    return recs


def get(path):
    for intento in range(3):
        try:
            req = urllib.request.Request(B + path, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                body = r.read()
                time.sleep(1.5)
                if not body.strip():
                    return []
                try:
                    txt = body.decode("utf-8")
                except UnicodeDecodeError:
                    txt = body.decode("cp1252")  # el API sirve algunas respuestas en Latin-1
                if txt.lstrip().startswith("<"):
                    return xml_records(txt)
                try:
                    return json.loads(txt)
                except ValueError:
                    (OUT / "_invente_debug.txt").write_text(f"{path}\n{r.headers}\n{txt[:3000]}", encoding="utf-8")
                    raise
        except Exception as e:
            print(f"  {path}: intento {intento + 1} falló: {e}", file=sys.stderr)
            time.sleep(10)
    raise SystemExit(f"INVENTE no responde en {path}")


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    n = len(data) if isinstance(data, (list, dict)) else "?"
    print(f"{name}: {n}", file=sys.stderr)


save("invente_formas_juridicas.json", get("FormasJuridicas"))
# Nota: EntidadesSPI?ambito=N devuelve «Acceso denegado» (WAF); CodComunidad devuelve 204. Se usan las llamadas que funcionan.
save("invente_entidades.json", get("EntidadesSPI"))
save("invente_entidades_filtros.json", get("EntidadesSPI_ConFiltros"))
prov = {}
for p in range(1, 53):
    prov[f"{p:02d}"] = get(f"EntidadesSPI_ConFiltros?CodProvincia={p}")
save("invente_por_provincia.json", prov)
