"""Decide en cada turno quién responde: el agente Gemini o el modo básico por reglas.

- Texto libre (desde que empieza la conversación de verdad) y eventos que necesitan criterio → agente.
- Nombre, edad, etapa y botones/formularios mecánicos (detalle, comparar, favorito, sobremesa…) → reglas
  (instantáneo; así el nombre nunca sale del servidor).
- Si el agente falla, tarda o responde algo inválido → reglas sobre el MISMO estado, sin perder progreso.
- Cambiar de nombre («me llamo…», «llámame…») también va por reglas: el nombre nuevo nunca llega a Gemini.

Cada respuesta dice quién la produjo (`motor`: gemini | reglas) y, si fueron las reglas, por qué (`motivo`:
diseño | ia_desactivada | fallback | alcance). `alcance` indica cómo se clasificó el mensaje (ver agent/guard.py). El log técnico registra solo fase, motor, motivo, modelo y duración:
nunca el texto del estudiante, su nombre ni la clave.
"""
import copy
import logging
import time

import llm

from . import rules
from .agent import guard, prompts, runner
from .state import STATE_VERSION

AGENT_PHASES = {"explore", "add_more", "discover", "edit", "results", "no_data", "share", "sobremesa"}
AGENT_EVENTS = set(prompts.EVENTOS)
CHAT_KEEP = 12
FALLBACK_NOTICE = "La IA no respondió a tiempo, así que seguí en modo básico. Tu progreso está a salvo."
log = logging.getLogger("pathfinder")

# cómo se registra en el historial un botón (para que el agente entienda lo que pasó)
ACTION_LABELS = {
    "finish_explore": "Quiero ver el resumen de mi perfil", "show_discovery": "Quiero volver al resumen de mi perfil",
    "confirm_profile": "Sí, me reconozco en el resumen", "show_results": "Muéstrame mis opciones de estudio",
    "recalc": "Recalcula mis opciones", "back_to_options": "Quiero volver a mis opciones",
    "add_more": "Quiero contarte algo más", "compare": "Comparar mis opciones", "family_prep": "Preparar la conversación en casa",
    "sobremesa": "Modo sobremesa", "share": "Guía para mi familia",
}


def _prepare(state):
    """Copia del estado con los campos nuevos (compatibilidad con estados guardados en el navegador)."""
    if not state or state.get("version") != STATE_VERSION:
        return None
    st = copy.deepcopy(state)
    st.setdefault("etapa", None)
    st.setdefault("chat", [])
    return st


def _uses_agent(st, text, action, cfg):
    if st is None or not llm.enabled(cfg):
        return False
    if action:
        return action in AGENT_EVENTS
    if text and rules.wants_name_change(st, text):
        return False
    return bool(text) and st["phase"] in AGENT_PHASES


def _log_chat(state, text, action, value, messages, alcance=None):
    chat = state.setdefault("chat", [])
    said = text or ACTION_LABELS.get(action)
    if text and alcance in ("manipulacion", "filtrado"):
        said = guard.OMITTED  # el historial no vuelve a llevar la instrucción al modelo
    elif text and alcance == "fuera":
        said = guard.OFF_TOPIC
    if action == "details" and value:
        said = f"Quiero ver el detalle de {value}"
    if said:
        chat.append({"r": "u", "t": said[:400]})
    bot = " ".join(m["text"] for m in messages if m.get("text"))
    if bot:
        chat.append({"r": "a", "t": bot[:500]})
    del chat[:-CHAT_KEEP]


def handle(state, message=None, action=None, value=None, ctx=None):
    cfg = ctx["cfg"]
    text = (message or "").strip()
    st = _prepare(state)
    ia_on = llm.enabled(cfg)
    res, modo, aviso = None, "ia" if ia_on else "reglas", None
    motor, motivo = "reglas", "diseño" if ia_on else "ia_desactivada"
    fase = (st or {}).get("phase", "inicio")
    t0 = time.monotonic()
    alcance = None

    if st is not None and text and guard.is_injection(text):
        # intento de cambiar las reglas o de ver lo interno: no llega a Gemini (igual con o sin IA)
        alcance, motivo = "manipulacion", "alcance"
        res = rules._resp(st, guard.safe_reply(st, "manipulacion"), ctx)
    elif _uses_agent(st, text, action, cfg):
        work = copy.deepcopy(st)
        out = runner.run_turn(work, ctx, text=text or None, evento=action if action in AGENT_EVENTS else None)
        if out:
            messages, modelo, alcance = out
            res = rules._resp(work, messages, ctx)
            res["modelo"] = modelo
            motor, motivo = "gemini", None
        else:
            modo, aviso, motivo = "reglas", FALLBACK_NOTICE, "fallback"

    if res is None:
        res = rules.handle(st if st is not None else state, message=message, action=action, value=value, ctx=ctx)

    res["state"].setdefault("etapa", None)
    _log_chat(res["state"], text, action, value, res["messages"], alcance)
    res["modo"] = modo
    res["motor"] = motor
    if motivo:
        res["motivo"] = motivo
    if alcance:
        res["alcance"] = alcance
    if aviso:
        res["aviso"] = aviso
    log.info("turno fase=%s motor=%s motivo=%s alcance=%s modelo=%s %.2fs", fase, motor, motivo or "-",
             alcance or "-", res.get("modelo") or "-", time.monotonic() - t0)
    return res
