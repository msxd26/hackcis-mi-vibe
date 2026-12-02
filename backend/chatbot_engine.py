"""Fachada de la conversación de PathFinder (compatibilidad con app.py y los tests).

La lógica vive en el paquete `pathfinder/`:
- state.py     estado del navegador y helpers de mensajes
- payloads.py  tarjetas, detalle, comparación, guía familiar y sobremesa (deterministas, solo datos cargados)
- rules.py     modo básico por reglas (respaldo sin IA) y botones mecánicos
- agent/       agente Gemini (LangChain): escucha, interpreta, decide la acción y explica
- router.py    decide agente o reglas en cada turno y aplica el respaldo
"""
import discovery as disc  # noqa: F401

from pathfinder.payloads import details_payload, family_card, family_summary, roadmap  # noqa: F401
from pathfinder.rules import MAX_TURNS, MIN_TURNS, analyze_answer, detect_concerns, handle  # noqa: F401
from pathfinder.state import STEPS, new_state, progress, recompute_profile  # noqa: F401

__all__ = ["disc", "details_payload", "family_card", "family_summary", "roadmap", "MAX_TURNS", "MIN_TURNS",
           "analyze_answer", "detect_concerns", "handle", "STEPS", "new_state", "progress", "recompute_profile"]
