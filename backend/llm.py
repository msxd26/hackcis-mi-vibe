"""Estado y utilidades de Gemini para el panel /admin.

La conversación con IA vive en `pathfinder/agent/` (LangChain). Este módulo solo guarda el resultado de la
última llamada (sin la API key), lista los modelos de la cuenta y hace la prueba de conexión.
"""
import json
import time
import urllib.error
import urllib.request

# Resultado de la última llamada a Gemini (se muestra en /admin). Nunca guarda la API key ni contenido.
LAST = {"ok": None, "cuando": None, "modelo": None, "uso": None, "detalle": None, "segundos": None}

RECOMMENDED_MODEL = "gemini-3.8-flash"
FALLBACK_MODEL = "gemini-flash-lite-latest"
DEFAULT_MODELS = [RECOMMENDED_MODEL, "gemini-flash-latest", FALLBACK_MODEL]
_NOT_CHAT = ("image", "tts", "audio", "live", "computer", "embedding", "customtools")


def record(ok, modelo, uso, detalle, segundos=None):
    LAST.update(ok=ok, cuando=time.strftime("%Y-%m-%d %H:%M:%S"), modelo=modelo, uso=uso, detalle=detalle,
                segundos=round(segundos, 1) if segundos is not None else None)


def enabled(cfg):
    return cfg.get("llm_enabled") == "Sí" and bool(cfg.get("gemini_api_key")) and bool(cfg.get("gemini_model"))


_HINTS = {
    400: "Solicitud inválida: revisa el nombre del modelo (ej. gemini-3.8-flash).",
    401: "API key inválida.",
    403: "Google rechazó la API key (inválida o sin permiso para Gemini).",
    404: "El modelo no existe: elige otro en Configuración (ej. gemini-3.8-flash).",
    429: "Límite de uso alcanzado (cuota). Espera o revisa tu plan.",
    500: "Error interno de Google. Intenta de nuevo en un momento.",
    503: "Gemini está saturado. Intenta de nuevo en un momento.",
    504: "Gemini no respondió a tiempo.",
}


def explain(exc):
    """Mensaje legible para el panel a partir de un error de Google (urllib o SDK). Nunca incluye la key."""
    if isinstance(exc, urllib.error.HTTPError):
        try:
            msg = json.loads(exc.read().decode("utf-8")).get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            msg = ""
        return f"HTTP {exc.code}. {_HINTS.get(exc.code, '')} {msg}".strip()
    text = str(exc)
    if "API key not valid" in text or "API_KEY_INVALID" in text:
        return f"HTTP 400. {_HINTS[401]}"
    for code, hint in _HINTS.items():
        if f"{code} " in text or f"({code})" in text or f"'code': {code}" in text:
            return f"HTTP {code}. {hint}"
    if isinstance(exc, TimeoutError) or "timed out" in text.lower() or "timeout" in type(exc).__name__.lower():
        return "Gemini no respondió a tiempo."
    return f"Sin conexión con Google: {type(exc).__name__}"


def list_models(cfg, timeout=10):
    """Modelos de tu cuenta que sirven para conversar (generateContent)."""
    key = cfg.get("gemini_api_key")
    if not key:
        return {"ok": False, "modelos": DEFAULT_MODELS, "detalle": "Guarda primero la API key para ver los modelos de tu cuenta."}
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                 headers={"x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "modelos": DEFAULT_MODELS, "detalle": explain(exc)}
    names = [m["name"].removeprefix("models/") for m in data.get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", []) and m.get("name", "").startswith("models/gemini")
             and not any(x in m["name"] for x in _NOT_CHAT)]
    return {"ok": True, "modelos": sorted(names) or DEFAULT_MODELS, "recomendado": RECOMMENDED_MODEL,
            "detalle": f"{len(names)} modelos disponibles en tu cuenta."}


def test_connection(cfg):
    """Prueba explícita desde /admin del modelo principal, con límite de tiempo finito."""
    from pathfinder.agent import model  # import diferido: no carga LangChain al importar este módulo

    if not (cfg.get("gemini_api_key") and cfg.get("gemini_model")):
        return {"ok": False, "detalle": "Falta la API key o el nombre del modelo en Configuración."}
    problem = model.invalid_model_name(cfg["gemini_model"])
    if problem:
        record(False, cfg.get("gemini_model"), "prueba", problem)
        return dict(LAST)
    text = model.ping(cfg)
    res = dict(LAST)
    if text:
        res["respuesta"] = text[:80]
    if cfg.get("llm_enabled") != "Sí":
        res["aviso"] = "La conexión se probó, pero «Usar IA» está en No: el chatbot usa solo reglas."
    return res
