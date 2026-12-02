"""Un turno del agente PathFinder: escuchar → interpretar → decidir la acción → responder.

Una sola llamada a Gemini por turno (salida estructurada `Turno`). Lo que devuelve se valida contra el catálogo
y el vocabulario del sistema, y la acción se ejecuta con los mismos constructores deterministas que usa el modo
básico. Las señales se guardan en el mismo formato que las reglas: si Gemini falla a mitad de la conversación,
el modo básico continúa sobre el mismo estado sin perder nada.
"""
import recommendation_engine as engine
from taxonomy import detect_areas, detect_courses
from textutil import normalize

from .. import rules
from ..payloads import _career, discovery_payload
from ..state import btn, msg, recompute_profile
from . import guard, model, prompts
from .schemas import Turno

MAX_MESSAGE = 1200
MAX_CAMINOS = 5


def run_turn(state, ctx, text=None, evento=None):
    """Muta `state` y devuelve (mensajes, modelo, alcance) o None si Gemini no respondió algo utilizable.

    `alcance` es la clasificación final del turno (dentro | ambiguo | fuera | manipulacion | filtrado). Si el
    turno queda fuera de alcance o la respuesta filtra algo interno, el texto de Gemini NO se muestra: se
    devuelve una redirección determinista (sin la marca `ia`) y no se guarda nada del mensaje en el perfil.
    """
    messages = prompts.build_messages(state, ctx, text=text, evento=evento)
    uso = f"evento {evento}" if evento else "conversar"
    turno, modelo = model.invoke(ctx["cfg"], messages, schema=Turno, uso=uso)
    if turno is None or not (turno.mensaje or "").strip():
        return None
    alcance = turno.alcance if text else "dentro"  # los eventos de la app no traen texto del estudiante
    secrets = [ctx["cfg"].get("gemini_api_key") or ""]
    produced = [turno.mensaje, *(c.porque for c in turno.caminos), *turno.chips]
    if any(guard.leaks(t, prompts.SYSTEM, secrets) for t in produced):
        alcance = "filtrado"
    if alcance in ("fuera", "manipulacion", "filtrado"):
        return guard.safe_reply(state, "manipulacion" if alcance != "fuera" else "fuera"), modelo, alcance
    if alcance == "ambiguo":  # se pide una aclaración: ni acciones ni señales con un mensaje que no se entiende
        turno = turno.model_copy(update={"accion": "conversar", "caminos": []})
    elif text:
        apply_signals(state, text, turno.senales, ctx)
    accion = prompts.EVENTOS[evento][1] if evento else turno.accion
    out = execute(state, ctx, turno, accion)
    return out, modelo, alcance


# ---------------------------------------------------------------- interpretar

def _merge(*lists, limit=None):
    out = list(dict.fromkeys(x for lst in lists for x in (lst or []) if x))
    return out[:limit] if limit else out


def apply_signals(state, text, s, ctx):
    """Guarda lo que interpretó Gemini como respuesta del estudiante, en el formato que usan las reglas.

    Cuando responde el agente, su lectura manda: las reglas detectan por palabras clave y se equivocan con el
    contexto («la dueña se enfermó» no es interés por la salud). De lo determinista solo se toman los cursos.
    """
    conociendo = state["phase"] in ("explore", "add_more")
    # las palabras libres de Gemini solo cuentan mientras lo conocemos (no las preguntas sobre caminos)
    palabras = _merge([str(w).strip().lower()[:40] for w in s.palabras], limit=6) if conociendo else []
    _, stems = detect_areas(" ".join(palabras))  # raíces del vocabulario para el puntaje del motor
    question = (state.get("current_q") or {}).get("text") or _last_bot_line(state) or "Cuéntame algo de ti"
    ans = {
        "text": text, "question": question, "ia": True,
        "areas": list(s.areas), "fortalezas": list(s.fortalezas), "valores": list(s.valores),
        "aprendizaje": list(s.aprendizaje), "cursos": detect_courses(text) if conociendo else [],
        "palabras": palabras, "keywords": _merge(stems, [normalize(w) for w in palabras]),
        "momento": s.momento.strip()[:70] if s.momento.strip().lower().startswith("cuando") else "",
    }
    if conociendo:
        state["turn"] = state.get("turn", 0) + 1
        key = f"t{state['turn']}"
        has_signal = any(ans[k] for k in ("areas", "fortalezas", "valores", "aprendizaje", "cursos", "palabras"))
    else:  # después de conocerlo, solo se suma algo nuevo de él si Gemini lo interpretó como tal
        key = f"extra{len(state['answers'])}"
        has_signal = bool(s.areas or s.fortalezas or s.valores or s.aprendizaje)
    if has_signal and not (s.no_sabe and not ans["areas"]):
        state["answers"][key] = {**ans, "qid": "ia"}
    p = state["profile"]
    for c in s.preocupaciones:
        if c not in p["preocupaciones"]:
            p["preocupaciones"].append(c)
        if c == "economica":
            p["preocupacion_economica"] = True
        if c == "duracion":
            p["prefiere_corta"] = True
    if s.presupuesto_mensual and s.presupuesto_mensual > 0:
        p["presupuesto"] = s.presupuesto_mensual
    recompute_profile(state)


def _last_bot_line(state):
    for line in reversed(state.get("chat") or []):
        if line["r"] == "a":
            return line["t"]
    return None


# ---------------------------------------------------------------- actuar

def _valid_caminos(turno, ctx):
    ids = {c.get("id") for c in ctx["carreras"]}
    seen, out = set(), []
    for c in turno.caminos:
        cid = str(c.id).strip().upper()
        if cid in ids and cid not in seen:
            seen.add(cid)
            out.append((cid, c))
    return out[:MAX_CAMINOS]


def _ia(m):
    m["ia"] = True
    return m


def execute(state, ctx, turno, accion):
    mensaje = turno.mensaje.strip()[:MAX_MESSAGE]
    caminos = _valid_caminos(turno, ctx)
    has_recs = bool(state.get("recommendations"))

    if accion == "detalle" and caminos:
        out = rules._details(state, caminos[0][0], ctx)
        return [_ia(msg(mensaje))] + out
    if accion == "comparar" and has_recs:
        return [_ia(msg(mensaje))] + rules._handle_action(state, "compare", None, ctx)
    if accion == "familia" and has_recs:
        return [_ia(msg(mensaje))] + rules._handle_action(state, "family_prep", None, ctx)
    if accion == "recomendar":
        out = _recommend(state, ctx, mensaje, caminos)
        if out:
            return out
    if accion == "mostrar_descubrimiento" and discovery_payload(state)["data"]["descubrimientos"]:
        out = rules._go_discover(state, ctx, prefix=mensaje)
        _ia(out[0])
        return out
    return [_ia(_conversation_message(state, turno, mensaje))]


def _recommend(state, ctx, mensaje, caminos):
    cfg = ctx["cfg"]
    profile = state["profile"]
    recs, porque = [], {}
    for cid, c in caminos:
        r = engine.recommendation_for(_career(ctx, cid), profile, cfg)
        r["compatibilidad"] = c.afinidad  # la lectura de Gemini de TODO lo que contó, no solo palabras clave
        recs.append(r)
        if 15 <= len(c.porque.strip()) <= 400:
            porque[cid] = c.porque.strip()
    result = engine.generate_recommendations(profile, ctx["carreras"], cfg)
    if not recs:
        if result["status"] != "ok":
            return None  # sin datos o sin señales: que el agente siga conversando
        recs = result["recommendations"]
    # el producto muestra N opciones (por defecto 3, configurable en /admin): se completan con las del motor
    # y, si Gemini propuso más, se muestran solo las primeras (él las ordena de mejor a peor)
    n = max(1, int(cfg.get("num_recomendaciones") or 3))
    recs = recs[:n]
    chosen = {r["id"] for r in recs}
    for r in result.get("recommendations", []):
        if len(recs) >= n:
            break
        if r["id"] not in chosen:
            recs.append(r)
            chosen.add(r["id"])
    out = rules.present_recommendations(state, ctx, recs, mensaje, porque=porque)
    _ia(out[0])
    return out


def _conversation_message(state, turno, mensaje):
    if state["phase"] == "add_more":
        state["phase"] = "explore"
    buttons = None
    if state["phase"] == "explore" and state.get("turn", 0) >= rules.MIN_TURNS - 1 and state["profile"]["areas"]:
        buttons = [rules.FINISH_BUTTON]
    elif state["phase"] in ("discover", "edit"):
        buttons = [btn("Sí, me reconozco: ver opciones de estudio", "confirm_profile"),
                   btn("Volver al resumen de mi perfil", "show_discovery")]
    elif state["phase"] in ("results", "no_data") and state.get("recommendations"):
        # F3: solo «Volver a mis opciones»; ← Atrás del encabezado ya cubre volver al perfil
        buttons = [btn("Volver a mis opciones", "back_to_options")]
    chips = [c.strip() for c in turno.chips if 0 < len(c.strip()) <= 40][:4] or None
    return msg(mensaje, buttons=buttons, chips=chips)
