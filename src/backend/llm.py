"""Cliente opcional de Gemini (se configura desde /admin).

Reglas de privacidad: nunca se envía el nombre ni la edad del estudiante.
Si algo falla, devuelve None y el chatbot sigue con reglas.
"""
import json
import logging
import urllib.error
import urllib.request

from taxonomy import AREAS, STRENGTHS

log = logging.getLogger(__name__)
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def enabled(cfg):
    return cfg.get("llm_enabled") == "Sí" and bool(cfg.get("gemini_api_key")) and bool(cfg.get("gemini_model"))


def _call(cfg, prompt, want_json, timeout=15):
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.4}}
    if want_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    req = urllib.request.Request(
        URL.format(model=cfg["gemini_model"]),
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": cfg["gemini_api_key"]},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text) if want_json else text.strip()
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError) as exc:
        log.warning("Gemini no disponible: %s", exc)
        return None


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
    out = _call(cfg, prompt, want_json=True)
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
    return _call(cfg, prompt, want_json=False)
