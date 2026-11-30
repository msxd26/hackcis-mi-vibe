"""Cliente opcional de Gemini (se configura desde /admin).

Reglas de privacidad: nunca se envía el nombre ni la edad del estudiante.
Si algo falla, devuelve None y el chatbot sigue con reglas.
"""
import json
import logging
import time
import urllib.error
import urllib.request

from taxonomy import AREAS, STRENGTHS

log = logging.getLogger(__name__)
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# Resultado de la última llamada a Gemini (se muestra en /admin). Nunca guarda la API key.
LAST = {"ok": None, "cuando": None, "modelo": None, "uso": None, "detalle": None}


def _record(ok, cfg, uso, detalle):
    LAST.update(ok=ok, cuando=time.strftime("%Y-%m-%d %H:%M:%S"), modelo=cfg.get("gemini_model"),
                uso=uso, detalle=detalle)


def _explain(exc):
    """Mensaje legible para el panel a partir del error de Google."""
    if isinstance(exc, urllib.error.HTTPError):
        try:
            msg = json.loads(exc.read().decode("utf-8")).get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            msg = ""
        hint = {400: "Solicitud inválida: revisa el nombre del modelo (ej. gemini-3.8-flash).",
                401: "API key inválida.", 403: "Google rechazó la API key (inválida o sin permiso para Gemini).",
                404: "El modelo no existe: elige otro en Configuración (ej. gemini-3.8-flash).",
                429: "Límite de uso alcanzado (cuota). Espera o revisa tu plan."}.get(exc.code, "")
        return f"HTTP {exc.code}. {hint} {msg}".strip()
    return f"Sin conexión con Google: {exc}"


def enabled(cfg):
    return cfg.get("llm_enabled") == "Sí" and bool(cfg.get("gemini_api_key")) and bool(cfg.get("gemini_model"))


def _call(cfg, prompt, want_json, timeout=15, uso="chat"):
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.4}}
    if want_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    model = str(cfg["gemini_model"]).strip()
    if not model or any(c.isspace() for c in model) or "/" in model:
        log.warning("Nombre de modelo inválido: %r", model)
        _record(False, cfg, uso, f"Nombre de modelo inválido: «{model}». Debe ser algo como gemini-3.8-flash "
                "(sin espacios). Corrígelo en Configuración → modelo.")
        return None
    req = urllib.request.Request(
        URL.format(model=model),
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": cfg["gemini_api_key"]},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        out = json.loads(text) if want_json else text.strip()
    except Exception as exc:  # noqa: BLE001 — cualquier fallo de Gemini cae a reglas, nunca rompe el chat
        log.warning("Gemini no disponible: %s", exc)
        _record(False, cfg, uso, _explain(exc))
        return None
    _record(True, cfg, uso, "Gemini respondió correctamente.")
    return out


RECOMMENDED_MODEL = "gemini-3.8-flash"
DEFAULT_MODELS = [RECOMMENDED_MODEL, "gemini-flash-latest", "gemini-flash-lite-latest"]
_NOT_CHAT = ("image", "tts", "audio", "live", "computer", "embedding", "customtools")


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
        return {"ok": False, "modelos": DEFAULT_MODELS, "detalle": _explain(exc)}
    names = [m["name"].removeprefix("models/") for m in data.get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", []) and m.get("name", "").startswith("models/gemini")
             and not any(x in m["name"] for x in _NOT_CHAT)]
    return {"ok": True, "modelos": sorted(names) or DEFAULT_MODELS, "recomendado": RECOMMENDED_MODEL,
            "detalle": f"{len(names)} modelos disponibles en tu cuenta."}


def test_connection(cfg):
    """Prueba explícita desde /admin. Devuelve el estado (ok, detalle...)."""
    if not (cfg.get("gemini_api_key") and cfg.get("gemini_model")):
        return {"ok": False, "detalle": "Falta la API key o el nombre del modelo en Configuración."}
    text = _call(cfg, "Responde solo con la palabra: listo", want_json=False, uso="prueba")
    res = dict(LAST)
    if text:
        res["respuesta"] = text[:80]
    if cfg.get("llm_enabled") != "Sí":
        res["aviso"] = "La conexión se probó, pero «Usar IA» está en No: el chatbot usa solo reglas."
    return res


def extract_profile(cfg, answer, question):
    """Clasifica una respuesta libre en áreas/fortalezas válidas del sistema."""
    if not enabled(cfg):
        return None
    prompt = (
        "Eres un asistente que clasifica respuestas de estudiantes peruanos de 15-17 años.\n"
        f"Pregunta: {question}\nRespuesta: {answer}\n\n"
        f"Áreas válidas: {list(AREAS.keys())}\nFortalezas válidas: {list(STRENGTHS.keys())}\n"
        'Devuelve JSON: {"areas": [...], "keywords": [palabras concretas en español, máx 5], '
        '"fortalezas": [...], "no_sabe": bool}. Usa solo valores de las listas válidas para areas y fortalezas.'
    )
    out = _call(cfg, prompt, want_json=True, uso="analizar respuesta")
    if not isinstance(out, dict):
        return None
    return {
        "areas": [a for a in out.get("areas", []) if a in AREAS],
        "keywords": [str(k).lower() for k in out.get("keywords", [])][:5],
        "fortalezas": [f for f in out.get("fortalezas", []) if f in STRENGTHS],
        "no_sabe": bool(out.get("no_sabe")),
    }


def answer_question(cfg, question, careers):
    """Responde dudas usando SOLO los datos de las carreras recomendadas (Req 10)."""
    if not enabled(cfg):
        return None
    data = json.dumps(careers, ensure_ascii=False)
    prompt = (
        "Eres Camino Real, un orientador vocacional empático para estudiantes de 15-17 años en Perú.\n"
        "Responde en español sencillo, máximo 90 palabras, tono cercano y sin juzgar.\n"
        "Usa ÚNICAMENTE estos datos; si la respuesta no está en ellos, dilo y sugiere consultar con la "
        "institución o un orientador. No inventes cifras, sueldos ni instituciones.\n"
        f"DATOS: {data}\n\nPREGUNTA DEL ESTUDIANTE: {question}"
    )
    return _call(cfg, prompt, want_json=False, uso="responder pregunta")
