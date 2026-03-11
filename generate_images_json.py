#!/usr/bin/env python3
import os
import json
import re
from collections import defaultdict, OrderedDict

# === CONFIGURACIÓN ===
IMAGES_DIR = "/home/tmp/pno/monitoring_operacional/"
OUTPUT_JSON = os.path.join(IMAGES_DIR, "imagenes.json")

# Satélites conocidos (alias incluidos). Ajusta según tus nombres reales.
SAT_WHITELIST = {
    "metopa","metop-a","metop1","metop01","a",
    "metopb","metop-b","metop2","metop02","b",
    "metopc","metop-c","metop3","metop03","c",
    "meteosat-8","meteosat8","meteosat-9","meteosat9",
    "meteosat-10","meteosat10","meteosat-11","meteosat11",
    "noaa18","noaa-18","noaa19","noaa-19",
    "npp","noaa20","noaa-20","noaa21","noaa-21",
    "noaa15", "noaa16", "noaa17", "suomi-npp", "suomi npp", 
    "fy-3D", "fy3D", "fg-3E", "fg3E", "npp",
}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\-]", "", s.lower())
SAT_WHITELIST_NORM = {_norm(s) for s in SAT_WHITELIST}

# === ORDEN PERSONALIZADO (menor = antes) ===
# Ejemplo: MHS detrás de AMSUB y SCATT el último
SAT_ORDER = [
    "amsua", "amsub", "mhs", "mwhs2", "sevb"
    "iasi", "cris", "seviri", "atms",
    "scatt", "scat", "ascat"  # pon variantes de scatterómetro al final
]
PRIORITY = {name: i*10 for i, name in enumerate(SAT_ORDER)}

def base_instrument(tipo: str) -> str:
    """Devuelve el token base (antes del primer '_'): iasi_h2o -> iasi."""
    return tipo.split("_", 1)[0].lower()

def tipo_priority(tipo: str) -> int:
    base = base_instrument(tipo)
    # Si el base está en la lista, usa su prioridad; si no, ponlo al medio (1000) y ordena alfabéticamente
    return PRIORITY.get(base, 1000)

def natural_key(s: str):
    """Orden natural para nombres de archivo: mezcla letras y números."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

# === REGEX ROBUSTA ===
pattern = re.compile(
    r"^bias_(?P<tipo>[a-z0-9_]+?)(?:_(?P<maybe_sat>[a-z0-9\-]+))?_(?P<stream>(?:IBERA\d+|AI[a-z0-9_]+))_latest\.png$",
    re.IGNORECASE
)

# Estructura de trabajo
estructura = defaultdict(lambda: {"convencionales": [], "satellite": defaultdict(list)})

# --- Parseo ---
for fname in sorted(os.listdir(IMAGES_DIR)):
    if not fname.lower().startswith("bias_") or not fname.lower().endswith(".png"):
        continue
    m = pattern.match(fname)
    if not m:
        continue

    tipo = m.group("tipo").lower()          # puede ser iasi_h2o, t_bright, etc.
    maybe_sat = (m.group("maybe_sat") or "").lower()
    stream = m.group("stream")

    # ¿ese último token es un satélite real?
    if _norm(maybe_sat) in SAT_WHITELIST_NORM:
        sat = maybe_sat
    else:
        # no es satélite (p.ej. h2o/ha2o) -> pasa a formar parte de tipo
        if maybe_sat:
            tipo = f"{tipo}_{maybe_sat}"
        sat = None

    # Conv vs sat: mantenemos tu criterio explícito
    if tipo in {"synop", "temp", "aircraft"}:
        estructura[stream]["convencionales"].append(fname)
    else:
        estructura[stream]["satellite"][tipo].append(fname)

# --- Ordenar antes de serializar ---
def to_ordered(din):
    """
    Convierte la estructura interna a una con orden:
    - streams: orden alfabético (IBERA3, IBERA4, ...)
    - 'convencionales': lista ordenada (natural)
    - 'satellite': dict ordenado por prioridad de instrumento (tipo base) y luego alfabético.
                   Dentro de cada tipo, archivos ordenados (natural).
    """
    streams_sorted = OrderedDict()
    for stream in sorted(din.keys(), key=natural_key):
        conv = sorted(din[stream]["convencionales"], key=natural_key)

        # ordenar claves de 'satellite'
        sat_dict = din[stream]["satellite"]
        sat_items = list(sat_dict.items())
        sat_items.sort(key=lambda kv: (tipo_priority(kv[0]), kv[0]))  # prioridad y alfabético

        sat_ord = OrderedDict()
        for tipo_key, files in sat_items:
            sat_ord[tipo_key] = sorted(files, key=natural_key)

        streams_sorted[stream] = {
            "convencionales": conv,
            "satellite": sat_ord
        }
    return streams_sorted

estructura_final = to_ordered(estructura)

# === Guardar JSON preservando el orden ===
with open(OUTPUT_JSON, "w") as f:
    json.dump(estructura_final, f, indent=2, ensure_ascii=False)

print(f"✅ Archivo JSON generado (ordenado): {OUTPUT_JSON}")
