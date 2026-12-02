"""API REST de PathFinder (monorepo mi-vibe) + servidor del frontend Angular compilado.

En producción un solo proceso sirve la app (frontend/dist) y /api/*: sin CORS ni dos despliegues.
En desarrollo, Angular corre aparte (`npm run dev`) y llama a /api por proxy.
"""
import os
import sys
from functools import wraps
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_from_directory

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chatbot_engine  # noqa: E402
import csv_loader  # noqa: E402
import recommendation_engine as engine  # noqa: E402
import llm  # noqa: E402
from pathfinder import router  # noqa: E402
import storage  # noqa: E402
from schema import CONFIG_FIELDS, FIELDSETS  # noqa: E402
from textutil import split_list, to_number  # noqa: E402

FRONTEND = Path(os.environ.get("FRONTEND_DIST",
                               Path(__file__).resolve().parents[1] / "frontend" / "dist" / "camino-real" / "browser"))
MAX_UPLOAD = 2 * 1024 * 1024

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD


def ctx():
    return {"cfg": storage.get_config(), "carreras": storage.get_carreras(), "perfiles": storage.get_perfiles()}


def require_admin(fn):
    """Si ADMIN_TOKEN está definido, exige la cabecera X-Admin-Token."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = os.environ.get("ADMIN_TOKEN")
        if token and request.headers.get("X-Admin-Token") != token:
            return jsonify({"error": "No autorizado"}), 401
        return fn(*args, **kwargs)
    return wrapper


def _kind_or_404(kind):
    if kind not in FIELDSETS:
        return None
    return kind


# ---------------------------------------------------------------- público

@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/public-config")
def public_config():
    cfg = storage.get_config()
    carreras = storage.get_carreras()
    return jsonify({
        "session_timeout_min": cfg.get("session_timeout_min") or 30,
        "total_carreras": len(carreras),
        "data_ready": len(carreras) >= 3,
        "steps": chatbot_engine.STEPS,
    })


@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True) or {}
    message = body.get("message")
    if message is not None and (not isinstance(message, str) or len(message) > 1000):
        return jsonify({"error": "Mensaje inválido (máx. 1000 caracteres)"}), 400
    # el router decide agente Gemini o modo básico; el turno cabe en el presupuesto de pathfinder/agent/model.py
    result = router.handle(body.get("state"), message=message, action=body.get("action"),
                           value=body.get("value"), ctx=ctx())
    return jsonify(result)


@app.post("/api/recommendations")
def recommendations():
    body = request.get_json(silent=True) or {}
    c = ctx()
    return jsonify(engine.generate_recommendations(body.get("profile") or {}, c["carreras"], c["cfg"]))


@app.get("/api/carreras/<cid>")
def carrera(cid):
    carreras = storage.get_carreras()
    c = next((x for x in carreras if x.get("id") == cid), None)
    if not c:
        return jsonify({"error": "No encontrada"}), 404
    return jsonify(chatbot_engine.details_payload(c, carreras)["data"])


@app.post("/api/compare")
def compare():
    body = request.get_json(silent=True) or {}
    return jsonify(engine.best_fit(body.get("recommendations") or [], body.get("priorities") or {}))


# ---------------------------------------------------------------- admin

@app.get("/api/admin/schema")
@require_admin
def admin_schema():
    return jsonify({"carreras": FIELDSETS["carreras"], "perfiles": FIELDSETS["perfiles"], "config": CONFIG_FIELDS})


@app.get("/api/admin/status")
@require_admin
def admin_status():
    out = {}
    for kind, fields in FIELDSETS.items():
        rows = storage.get_rows(kind)
        missing = {f["key"]: sum(1 for r in rows if r.get(f["key"]) in (None, "", [])) for f in fields}
        invalid = [{"id": r.get("id"), "errores": e} for r in rows if (e := csv_loader.validate_row(r, fields))]
        out[kind] = {"total": len(rows), "faltantes_por_campo": missing, "filas_con_errores": invalid}
    cfg = storage.get_config()
    out["config"] = {"llm_listo": bool(cfg.get("gemini_api_key") and cfg.get("gemini_model")),
                     "llm_activo": cfg.get("llm_enabled") == "Sí",
                     "llm_ultima": llm.LAST}
    return jsonify(out)


@app.get("/api/admin/llm-models")
@require_admin
def admin_llm_models():
    return jsonify(llm.list_models(storage.get_config()))


@app.post("/api/admin/llm-test")
@require_admin
def admin_llm_test():
    return jsonify(llm.test_connection(storage.get_config()))


@app.get("/api/admin/<kind>")
@require_admin
def admin_list(kind):
    if not _kind_or_404(kind):
        return jsonify({"error": "Tipo inválido"}), 404
    fields = FIELDSETS[kind]
    rows = storage.get_rows(kind)
    return jsonify([{**r, "_faltantes": csv_loader.missing_fields(r, fields),
                     "_errores": csv_loader.validate_row(r, fields)} for r in rows])


@app.put("/api/admin/<kind>/<rid>")
@require_admin
def admin_upsert(kind, rid):
    if not _kind_or_404(kind):
        return jsonify({"error": "Tipo inválido"}), 404
    fields = FIELDSETS[kind]
    body = request.get_json(silent=True) or {}
    row = csv_loader.coerce_row(body, fields)
    errors = csv_loader.validate_row(row, fields)
    if errors:
        return jsonify({"error": "Datos inválidos", "errores": errors}), 400
    rows = storage.get_rows(kind)
    if row["id"] != rid and any(r.get("id") == row["id"] for r in rows):
        return jsonify({"error": f"Ya existe el ID {row['id']}"}), 409
    idx = next((i for i, r in enumerate(rows) if r.get("id") == rid), None)
    if idx is None:
        rows.append(row)
    else:
        if rows[idx].get("extra"):
            row["extra"] = rows[idx]["extra"]
        rows[idx] = row
    storage.save_rows(kind, rows)
    return jsonify(row)


@app.delete("/api/admin/<kind>/<rid>")
@require_admin
def admin_delete(kind, rid):
    if not _kind_or_404(kind):
        return jsonify({"error": "Tipo inválido"}), 404
    rows = [r for r in storage.get_rows(kind) if r.get("id") != rid]
    storage.save_rows(kind, rows)
    return jsonify({"ok": True})


@app.post("/api/admin/<kind>/upload")
@require_admin
def admin_upload(kind):
    """Sube un CSV. mode=replace (default) o merge (actualiza por ID). dry_run=1 solo valida."""
    if not _kind_or_404(kind):
        return jsonify({"error": "Tipo inválido"}), 404
    f = request.files.get("file")
    if not f:
        return jsonify({"error": "Falta el archivo"}), 400
    raw = f.read()
    for enc in ("utf-8-sig", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    parsed = csv_loader.parse_csv(text, kind)
    if request.args.get("dry_run") == "1":
        return jsonify({**parsed, "rows": len(parsed["rows"])})
    if request.args.get("mode") == "merge":
        existing = {r["id"]: r for r in storage.get_rows(kind)}
        for r in parsed["rows"]:
            base = existing.get(r["id"], {})
            existing[r["id"]] = {**base, **{k: v for k, v in r.items() if v is not None}}
        rows = list(existing.values())
    else:
        rows = parsed["rows"]
    storage.save_rows(kind, rows)
    return jsonify({"guardadas": len(rows), "errors": parsed["errors"],
                    "unmapped_columns": parsed["unmapped_columns"]})


@app.get("/api/admin/<kind>/export")
@require_admin
def admin_export(kind):
    if not _kind_or_404(kind):
        return jsonify({"error": "Tipo inválido"}), 404
    data = csv_loader.to_csv(storage.get_rows(kind), kind)
    return Response(data, mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=manantial-{kind}.csv"})


@app.get("/api/admin/config")
@require_admin
def admin_get_config():
    cfg = storage.get_config()
    key = cfg.get("gemini_api_key") or ""
    cfg["gemini_api_key"] = ("•" * 8 + key[-4:]) if key else ""
    return jsonify(cfg)


@app.put("/api/admin/config")
@require_admin
def admin_put_config():
    body = request.get_json(silent=True) or {}
    allowed = {f["key"]: f for f in CONFIG_FIELDS}
    values, errors = {}, []
    for k, v in body.items():
        f = allowed.get(k)
        if not f:
            continue
        if f["type"] == "secret" and isinstance(v, str) and v.startswith("•"):
            continue  # valor enmascarado: no cambiar
        if f["type"] == "number":
            n = to_number(v)
            if n is None:
                errors.append(f"'{f['label']}' debe ser numérico")
                continue
            v = n
        elif f["type"] == "list":
            v = split_list(v)
        elif f["type"] == "choice" and v not in f["options"]:
            errors.append(f"'{f['label']}' inválido")
            continue
        values[k] = v
    if errors:
        return jsonify({"error": "Configuración inválida", "errores": errors}), 400
    cfg = storage.save_config(values)
    cfg["gemini_api_key"] = "•" * 8 + cfg["gemini_api_key"][-4:] if cfg.get("gemini_api_key") else ""
    return jsonify(cfg)


# ---------------------------------------------------------------- frontend (SPA de Angular)

@app.get("/", defaults={"path": ""})
@app.get("/<path:path>")
def frontend(path):
    """Archivos del build de Angular; cualquier otra ruta (/, /admin…) devuelve index.html."""
    if path.startswith("api/"):
        return jsonify({"error": "No encontrado"}), 404
    if not (FRONTEND / "index.html").is_file():
        return Response("El frontend no está compilado. Ejecuta `npm run build` en la raíz del repo, "
                        "o usa `npm run dev` y abre http://localhost:4300.", 503, mimetype="text/plain")
    if path and (FRONTEND / path).is_file():
        return send_from_directory(FRONTEND, path)
    return send_from_directory(FRONTEND, "index.html")


@app.errorhandler(413)
def too_large(_):
    return jsonify({"error": "Archivo demasiado grande (máx. 2 MB)"}), 413


if __name__ == "__main__":
    import logging
    logging.getLogger("llm").setLevel(logging.INFO)  # etapa, duración y causa de cada llamada a Gemini
    logging.basicConfig(format="%(message)s")
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
