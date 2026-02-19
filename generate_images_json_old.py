#!/usr/bin/env python3
import os
import json
import re
from collections import defaultdict

# === CONFIGURACIÓN ===
# Directorio donde están las imágenes (ajústalo según tu cron)
IMAGES_DIR = "/home/tmp/pno/monitoring_ibera/"
OUTPUT_JSON = os.path.join(IMAGES_DIR, "imagenes.json")

# === EXPRESIÓN REGULAR ===
# Coincide con nombres tipo: bias_amsua_metop2_IBERA3_latest.png
pattern = re.compile(r"bias_(?P<tipo>[a-z0-9]+)(?:_(?P<sat>[^_]+))?_(?P<stream>IBERA\d+)_latest\.png", re.IGNORECASE)

# Estructura: { stream: { "convencionales": [], "satellite": {instrumento: []} } }
estructura = defaultdict(lambda: {"convencionales": [], "satellite": defaultdict(list)})

for fname in sorted(os.listdir(IMAGES_DIR)):
    if not fname.startswith("bias_") or not fname.endswith(".png"):
        continue

    m = pattern.match(fname)
    if not m:
        continue

    tipo = m.group("tipo").lower()
    sat = m.group("sat")
    stream = m.group("stream")

    if tipo in ["synop", "temp", "aircraft"]:
        estructura[stream]["convencionales"].append(fname)
    else:
        estructura[stream]["satellite"][tipo].append(fname)

# Convierte defaultdicts anidados en dict normales
def to_dict(d):
    if isinstance(d, defaultdict):
        d = {k: to_dict(v) for k, v in d.items()}
    return d

estructura_final = to_dict(estructura)

# === GUARDA JSON ===
with open(OUTPUT_JSON, "w") as f:
    json.dump(estructura_final, f, indent=2, ensure_ascii=False)

print(f"✅ Archivo JSON generado: {OUTPUT_JSON}")

