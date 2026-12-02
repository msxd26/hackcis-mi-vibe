"""Cliente opcional de Gemini (se configura desde /admin).

Reglas de privacidad: nunca se envía el nombre ni la edad del estudiante.
Si algo falla, devuelve None y el chatbot sigue con reglas.
"""
import contextlib
import contextvars
import json
import logging
import socket
import time
import urllib.error
import urllib.request

from discovery import VALUES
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


# Presupuesto de tiempo de Gemini para UN turno del chat. Un turno puede hacer varias llamadas seguidas
# (interpretar respuesta + elegir pregunta) y la suma debe quedar bajo el timeout del frontend (20 s,
# REQUEST_TIMEOUT_MS): si se agota, el resto del turno sigue con reglas.
CALL_TIMEOUT = 9
TURN_BUDGET = 14
MIN_CALL_TIME = 2
_deadline = contextvars.ContextVar("gemini_deadline", default=None)


@contextlib.contextmanager
def turn_budget(seconds=TURN_BUDGET):
    token = _deadline.set(time.monotonic() + seconds)
    try:
        yield
    finally:
        _deadline.reset(token)


def _is_timeout(exc):
    return isinstance(exc, (TimeoutError, socket.timeout)) or (
        isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, (TimeoutError, socket.timeout)))


def _list(out, key):
    v = out.get(key)
    return v if isinstance(v, list) else []


def enabled(cfg):
    return cfg.get("llm_enabled") == "Sí" and bool(cfg.get("gemini_api_key")) and bool(cfg.get("gemini_model"))


def _call(cfg, prompt, want_json, timeout=CALL_TIMEOUT, uso="chat"):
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
    deadline = _deadline.get()
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining < MIN_CALL_TIME:
            log.info("Sin tiempo para Gemini en este turno (%s): sigo con reglas", uso)
            return None
        timeout = min(timeout, remaining)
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
        if _is_timeout(exc):
            _record(False, cfg, uso, f"Gemini tardó más de {timeout:.0f} s; el chat siguió con reglas.")
            if deadline is not None:
                _deadline.set(0)  # si una llamada venció, no esperamos otra en el mismo turno
        else:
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


SYSTEM = (
    "Eres PathFinder, un acompañante de descubrimiento personal para estudiantes peruanos de 15 a 17 años. "
    "No eres un test ni eliges carreras: escuchas historias reales y ayudas a que el estudiante se conozca. "
    "Hablas en español sencillo y cercano (tú), sin juzgar, sin tecnicismos y sin inventar datos.\n"
)


def extract_profile(cfg, answer, question):
    """ESCUCHAR / INTERPRETAR: transforma una historia en señales válidas del sistema (nunca carreras)."""
    if not enabled(cfg):
        return None
    prompt = (
        SYSTEM
        + "Tarea: interpreta la respuesta del estudiante y extrae señales. Solo puedes usar valores de las listas.\n"
        f"Pregunta: {question}\nRespuesta: {answer}\n\n"
        f"Áreas válidas: {list(AREAS.keys())}\nFortalezas válidas: {list(STRENGTHS.keys())}\n"
        f"Valores válidos: {list(VALUES.keys())}\n"
        "Devuelve JSON: {\"areas\": [...], \"keywords\": [palabras concretas que usó el estudiante, máx 5], "
        "\"fortalezas\": [...], \"valores\": [...], "
        "\"momento\": \"si cuenta una experiencia concreta, un título en segunda persona y pasado de máx. 8 palabras "
        "que empiece con 'Cuando' (ej.: 'Cuando organizaste el campeonato del colegio'); si no, cadena vacía\", "
        "\"no_sabe\": bool}.\n"
        "Infiere fortalezas solo si la historia las muestra (organizar un campeonato → liderazgo, organización). "
        "No adivines: si dudas, deja la lista vacía."
    )
    out = _call(cfg, prompt, want_json=True, uso="interpretar respuesta")
    if not isinstance(out, dict):
        return None
    momento = str(out.get("momento") or "").strip()
    return {
        "areas": [a for a in _list(out, "areas") if a in AREAS],
        "keywords": [str(k).lower() for k in _list(out, "keywords")][:5],
        "fortalezas": [f for f in _list(out, "fortalezas") if f in STRENGTHS],
        "valores": [v for v in _list(out, "valores") if v in VALUES],
        "momento": momento[:70] if momento.lower().startswith("cuando") else "",
        "no_sabe": bool(out.get("no_sabe")),
    }


def next_question(cfg, last_answer, candidates):
    """PROFUNDIZAR: elige la siguiente mejor pregunta entre candidatas del motor y la adapta a lo que dijo.

    candidates: [{"id", "text", "motivo"}]. Devuelve {"id", "text"} o None. La IA no puede inventar el tema:
    solo reformula una de las candidatas.
    """
    if not enabled(cfg) or not candidates:
        return None
    opts = "\n".join(f"- id={c['id']} · motivo: {c['motivo']} · pregunta base: {c['text']}" for c in candidates)
    prompt = (
        SYSTEM
        + "Tarea: actúa como un entrevistador experto. Elige UNA pregunta candidata, la que más ayude a que el "
        "estudiante se descubra a partir de lo último que dijo, y reescríbela de forma natural conectándola con "
        "sus palabras. Máximo 30 palabras, una sola pregunta, abierta (no de sí/no), concreta (pide una "
        "experiencia o ejemplo real), sin lenguaje abstracto ni mencionar carreras.\n"
        f"Lo último que dijo: {last_answer}\n\nCandidatas:\n{opts}\n\n"
        'Devuelve JSON: {"id": "<id de la candidata>", "pregunta": "<texto>"}'
    )
    out = _call(cfg, prompt, want_json=True, uso="elegir siguiente pregunta")
    if not isinstance(out, dict):
        return None
    ids = {c["id"] for c in candidates}
    text = str(out.get("pregunta") or "").strip()
    if out.get("id") not in ids or not (10 <= len(text) <= 220) or "?" not in text:
        return None
    return {"id": out["id"], "text": text}


def explain_paths(cfg, items):
    """EXPLICAR: reescribe en lenguaje cálido el «¿por qué?» de cada camino usando SOLO la evidencia dada.

    items: [{"id", "nombre", "frases": [...], "senales": [...]}]. Devuelve {id: texto} (puede ser parcial).
    """
    if not enabled(cfg) or not items:
        return {}
    data = json.dumps(items, ensure_ascii=False)
    prompt = (
        SYSTEM
        + "Tarea: para cada camino, explica en 1 o 2 frases (máx. 45 palabras) por qué es compatible con el "
        "estudiante, hablándole de tú y citando lo que dijo (frases) y lo que eso muestra (señales). "
        "Usa ÚNICAMENTE esa información: no menciones sueldos, instituciones, porcentajes ni datos que no estén. "
        "No digas que es la mejor opción ni que debe elegirla. Ejemplo de tono: 'Mencionaste varias veces que "
        "disfrutas dibujar y crear cosas visuales; en Diseño Gráfico eso es el día a día.'\n"
        f"DATOS: {data}\n"
        'Devuelve JSON: {"<id>": "<explicación>", ...}'
    )
    out = _call(cfg, prompt, want_json=True, uso="explicar caminos")
    if not isinstance(out, dict):
        return {}
    valid = {i["id"] for i in items}
    return {k: str(v).strip() for k, v in out.items() if k in valid and isinstance(v, str) and 15 <= len(v) <= 400}


def answer_question(cfg, question, careers):
    """Responde dudas usando SOLO los datos de las carreras compatibles (Req 10)."""
    if not enabled(cfg):
        return None
    data = json.dumps(careers, ensure_ascii=False)
    prompt = (
        SYSTEM
        + "Responde la duda en máximo 90 palabras. Usa ÚNICAMENTE estos datos; si la respuesta no está en ellos, "
        "dilo y sugiere consultar con la institución o un orientador. No inventes cifras, sueldos ni "
        "instituciones. Recuerda: orientas, no decides por el estudiante.\n"
        f"DATOS: {data}\n\nPREGUNTA DEL ESTUDIANTE: {question}"
    )
    return _call(cfg, prompt, want_json=False, uso="responder pregunta")
