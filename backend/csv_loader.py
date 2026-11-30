"""Carga y validación de manantial-carreras.csv y manantial-perfiles.csv.

- Acepta separador "," o ";" y archivos con BOM (Excel).
- Mapea nombres de columna por alias (ver schema.py).
- Las columnas desconocidas se conservan en "extra" para no perder información.
- Los campos vacíos quedan como None: se completan luego desde /admin.
"""
import csv
import io

from schema import FIELDSETS
from textutil import normalize, split_list, to_number


def _column_map(headers, fields):
    lookup = {}
    for f in fields:
        for name in [f["key"], f["label"], *f.get("aliases", [])]:
            lookup[normalize(name).replace(" ", "_")] = f["key"]
    mapping = {}
    for h in headers:
        key = normalize(h).replace(" ", "_")
        mapping[h] = lookup.get(key)
    return mapping


def coerce_row(raw, fields):
    """Normaliza tipos de una fila (dict con claves del schema)."""
    row = {}
    for f in fields:
        v = raw.get(f["key"])
        if isinstance(v, str):
            v = v.strip()
        if v in ("", None, []):
            row[f["key"]] = None
            continue
        if f["type"] == "number":
            row[f["key"]] = to_number(v)
        elif f["type"] == "list":
            row[f["key"]] = split_list(v)
        elif f["type"] == "choice":
            row[f["key"]] = _match_choice(v, f["options"])
        else:
            row[f["key"]] = str(v)
    if raw.get("extra"):
        row["extra"] = raw["extra"]
    return row


def _match_choice(value, options):
    nv = normalize(value)
    for opt in options:
        if normalize(opt) == nv:
            return opt
    aliases = {"si": "Sí", "s": "Sí", "true": "Sí", "1": "Sí", "no": "No", "false": "No", "0": "No",
               "universitaria": "Carrera universitaria", "universidad": "Carrera universitaria",
               "carrera": "Carrera universitaria", "tecnico": "Programa técnico",
               "tecnica": "Programa técnico", "instituto": "Programa técnico"}
    for k, opt in aliases.items():
        if (nv == k or nv.startswith(k)) and opt in options:
            return opt
    return str(value)


def validate_row(row, fields):
    errors = []
    for f in fields:
        v = row.get(f["key"])
        if f.get("required") and v in (None, "", []):
            errors.append(f"Falta '{f['label']}'")
        elif f["type"] == "number" and v is not None and not isinstance(v, (int, float)):
            errors.append(f"'{f['label']}' debe ser numérico")
        elif f["type"] == "choice" and v is not None and v not in f["options"]:
            errors.append(f"'{f['label']}' debe ser uno de: {', '.join(f['options'])}")
    if "pension_mensual_min_soles_ref" in row:
        lo, hi = row.get("pension_mensual_min_soles_ref"), row.get("pension_mensual_max_soles_ref")
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and lo > hi:
            errors.append("La pensión mínima es mayor que la máxima")
    return errors


def missing_fields(row, fields):
    return [f["key"] for f in fields if row.get(f["key"]) in (None, "", [])]


def derive_carrera(row):
    """Completa campos vacíos SOLO con información presente en la misma fila.

    - examen_admision: si los requisitos mencionan examen/evaluación/prueba de ingreso.
    - costos_adicionales: requisitos que hablan de "costo".
    - opcion_publica: pensión mínima 0 implica que existe una opción gratuita (pública).
    Lo que no se puede deducir queda vacío para completarse desde /admin.
    """
    reqs = row.get("requisitos") or []
    norm = [normalize(r) for r in reqs]
    if row.get("examen_admision") is None:
        if any("algunas instituciones" in r and ("examen" in r or "prueba" in r) for r in norm):
            row["examen_admision"] = "Depende de la institución"
        elif any(k in r for r in norm for k in ("examen de admision", "evaluacion de ingreso", "prueba de aptitud")):
            row["examen_admision"] = "Sí"
    if row.get("costos_adicionales") is None:
        costs = [r for r, n in zip(reqs, norm) if "costo" in n]
        if costs:
            row["costos_adicionales"] = "; ".join(costs)
    if row.get("opcion_publica") is None and row.get("pension_mensual_min_soles_ref") == 0:
        row["opcion_publica"] = "Sí"
    return row


def parse_csv(text, kind):
    """Devuelve {rows, errors, unmapped_columns}. errors: [{fila, id, errores}]."""
    fields = FIELDSETS[kind]
    text = text.lstrip("﻿")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    headers = reader.fieldnames or []
    mapping = _column_map(headers, fields)
    unmapped = [h for h, k in mapping.items() if k is None]

    rows, errors, seen = [], [], set()
    for i, raw in enumerate(reader, start=2):
        if not any((v or "").strip() for v in raw.values() if isinstance(v, str)):
            continue
        data, extra = {}, {}
        for h, v in raw.items():
            if h is None:
                continue
            k = mapping.get(h)
            if k:
                data[k] = v
            elif v not in (None, ""):
                extra[h] = v
        if extra:
            data["extra"] = extra
        row = coerce_row(data, fields)
        if kind == "carreras":
            derive_carrera(row)
        errs = validate_row(row, fields)
        if row.get("id") in seen:
            errs.append(f"ID duplicado: {row.get('id')}")
        seen.add(row.get("id"))
        if errs:
            errors.append({"fila": i, "id": row.get("id"), "errores": errs})
        rows.append(row)
    return {"rows": rows, "errors": errors, "unmapped_columns": unmapped}


def to_csv(rows, kind):
    fields = FIELDSETS[kind]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([f["key"] for f in fields])
    for r in rows:
        line = []
        for f in fields:
            v = r.get(f["key"])
            line.append("; ".join(v) if isinstance(v, list) else ("" if v is None else v))
        writer.writerow(line)
    return "﻿" + out.getvalue()
