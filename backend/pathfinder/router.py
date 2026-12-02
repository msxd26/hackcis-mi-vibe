"""Decide en cada turno quién responde: el agente Gemini o el modo básico por reglas.

- Texto libre (desde que empieza la conversación de verdad) y eventos que necesitan criterio → agente.
- Nombre, edad, etapa y botones/formularios mecánicos (detalle, comparar, favorito, sobremesa…) → reglas
  (instantáneo; así el nombre nunca sale del servidor).
- Si el agente falla, tarda o responde algo inválido → reglas sobre el MISMO estado, sin perder progreso.
"""
import copy

import llm

from . import rules
from .agent import prompts, runner
from .state import STATE_VERSION

AGENT_PHASES = {"explore", "add_more", "discover", "edit", "results", "no_data", "share", "sobremesa"}
AGENT_EVENTS = set(prompts.EVENTOS)
CHAT_KEEP = 12
FALLBACK_NOTICE = "La IA no respondió a tiempo, así que seguí en modo básico. Tu progreso está a salvo."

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
    return bool(text) and st["phase"] in AGENT_PHASES


def _log_chat(state, text, action, value, messages):
    chat = state.setdefault("chat", [])
    said = text or ACTION_LABELS.get(action)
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

    if _uses_agent(st, text, action, cfg):
        work = copy.deepcopy(st)
        out = runner.run_turn(work, ctx, text=text or None, evento=action if action in AGENT_EVENTS else None)
        if out:
            messages, modelo = out
            res = rules._resp(work, messages, ctx)
            res["modelo"] = modelo
        else:
            modo, aviso = "reglas", FALLBACK_NOTICE

    if res is None:
        res = rules.handle(st if st is not None else state, message=message, action=action, value=value, ctx=ctx)

    res["state"].setdefault("etapa", None)
    _log_chat(res["state"], text, action, value, res["messages"])
    res["modo"] = modo
    if aviso:
        res["aviso"] = aviso
    return res
