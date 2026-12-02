"""Acceso a Gemini con LangChain: salida estructurada, razonamiento bajo, respaldo y límites de tiempo.

Cada turno hace UNA llamada al modelo principal. Medido con la clave real, gemini-3.8-flash tarda 4-9 s con
este prompt, con picos de 12-21 s. Para que esos picos no frenen la conversación, si el principal no responde
en HEDGE_AFTER s se lanza en paralelo el modelo de respaldo (lite, 1-2 s): se prefiere el principal si llega
dentro de CALL_TIMEOUT; si no, ya está lista la respuesta del respaldo. Si ambos fallan, el router responde con
el modo básico por reglas. Todo cabe en TURN_BUDGET, por debajo de los 20 s del frontend (REQUEST_TIMEOUT_MS).
"""
import concurrent.futures
import functools
import logging
import os
import time

import llm

log = logging.getLogger("llm")

CALL_TIMEOUT = float(os.environ.get("GEMINI_CALL_TIMEOUT", 9))   # límite del modelo principal
HEDGE_AFTER = float(os.environ.get("GEMINI_HEDGE_AFTER", 4))      # cuándo lanzar el respaldo en paralelo
TURN_BUDGET = float(os.environ.get("GEMINI_TURN_BUDGET", 14))     # tope total del turno
MIN_ATTEMPT_TIME = 1.0

_pool = concurrent.futures.ThreadPoolExecutor(max_workers=8, thread_name_prefix="gemini")


def invalid_model_name(model):
    model = str(model or "").strip()
    if not model or any(c.isspace() for c in model) or "/" in model:
        return (f"Nombre de modelo inválido: «{model}». Debe ser algo como {llm.RECOMMENDED_MODEL} (sin espacios). "
                "Corrígelo en Configuración → modelo.")
    return None


def thinking_kwargs(model):
    """Los modelos con razonamiento «piensan» por defecto (~500 tokens que no usamos): con gemini-3.8-flash eso
    llevaba cada llamada a 6-12 s. Con razonamiento bajo baja a ~3 s. `minimal` no lo aceptan todos (HTTP 400)."""
    if model.startswith("gemini-3"):
        return {"thinking_level": "low"}
    if model.startswith("gemini-2.5-flash"):
        return {"thinking_budget": 0}
    return {}


# El SDK de Google manda el timeout como plazo al servidor y exige al menos 10 s ("Minimum allowed deadline is
# 10s"). Por eso el cliente usa un plazo amplio fijo y el tiempo real lo controla un tope de reloj por intento.
SDK_TIMEOUT = 30


@functools.lru_cache(maxsize=8)
def _chat(model, api_key):
    """Cliente LangChain cacheado: crear el cliente en cada turno agregaba un arranque en frío de varios segundos."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model=model, google_api_key=api_key, timeout=SDK_TIMEOUT, max_retries=0,
                                  **thinking_kwargs(model))


def models_for(cfg):
    """(principal, respaldo | None)."""
    primary = str(cfg.get("gemini_model") or "").strip()
    backup = str(cfg.get("gemini_model_respaldo") or "").strip()
    if not backup or backup == primary or invalid_model_name(backup):
        backup = None
    return primary, backup


def _run(model, api_key, schema, messages):
    """Se ejecuta en un hilo: si vence su límite, el turno sigue y este resultado tardío se descarta."""
    chat = _chat(model, api_key)
    runnable = chat.with_structured_output(schema, method="json_schema") if schema else chat
    out = runnable.invoke(messages)
    if out is None or (schema and not isinstance(out, schema)):
        raise ValueError("respuesta vacía o con un formato inesperado")
    return out


class _Attempt:
    def __init__(self, model, cfg, schema, messages):
        self.model, self.started = model, time.monotonic()
        self.future = _pool.submit(_run, model, cfg["gemini_api_key"], schema, messages)

    def wait(self, until, uso, final):
        """Espera hasta `until`. Devuelve ("ok", resultado) | ("error", None) | ("pendiente", None)."""
        try:
            out = self.future.result(timeout=max(0.0, until - time.monotonic()))
        except concurrent.futures.TimeoutError:
            if final:
                took = time.monotonic() - self.started
                log.warning("Gemini [%s] %s no respondió en %.1f s", uso, self.model, took)
                llm.record(False, self.model, uso, f"Gemini tardó más de {took:.0f} s; se usó el respaldo o el "
                                                   "modo básico.", took)
            return "pendiente", None
        except Exception as exc:  # noqa: BLE001 — cualquier fallo pasa al respaldo o a reglas
            took = time.monotonic() - self.started
            log.warning("Gemini [%s] %s falló tras %.1f s: %s", uso, self.model, took, type(exc).__name__)
            llm.record(False, self.model, uso, llm.explain(exc), took)
            return "error", None
        took = time.monotonic() - self.started
        log.info("Gemini [%s] %s ok en %.1f s", uso, self.model, took)
        llm.record(True, self.model, uso, "Gemini respondió correctamente.", took)
        return "ok", out


def invoke(cfg, messages, schema=None, uso="conversar", budget=None):
    """Llama a Gemini dentro del presupuesto (principal + respaldo en paralelo si tarda).

    Devuelve (resultado | None, modelo | None).
    """
    problem = invalid_model_name(cfg.get("gemini_model"))
    if problem:
        llm.record(False, cfg.get("gemini_model"), uso, problem)
        return None, None
    budget = TURN_BUDGET if budget is None else budget
    t0 = time.monotonic()
    deadline = t0 + budget
    primary_deadline = t0 + min(CALL_TIMEOUT, budget)
    primary, backup = models_for(cfg)

    main = _Attempt(primary, cfg, schema, messages)
    status, out = main.wait(min(t0 + HEDGE_AFTER, primary_deadline), uso, final=False)
    if status == "ok":
        return out, primary
    second = None
    if backup and deadline - time.monotonic() >= MIN_ATTEMPT_TIME:
        second = _Attempt(backup, cfg, schema, messages)
    if status == "pendiente":
        status, out = main.wait(primary_deadline, uso, final=True)
        if status == "ok":
            return out, primary
    if second:
        status, out = second.wait(deadline, uso, final=True)
        if status == "ok":
            return out, backup
    return None, None


def ping(cfg):
    """Prueba de conexión: texto plano con el modelo principal (sin respaldo), límite finito."""
    primary_only = {**cfg, "gemini_model_respaldo": ""}
    out, _ = invoke(primary_only, [("human", "Responde solo con la palabra: listo")], uso="prueba",
                    budget=CALL_TIMEOUT)
    text = getattr(out, "content", out)
    if isinstance(text, list):  # algunos modelos devuelven partes
        text = " ".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in text)
    return str(text).strip() if text else None
