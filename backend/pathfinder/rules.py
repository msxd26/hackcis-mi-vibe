"""Modo básico por reglas (respaldo cuando Gemini no está disponible).

Entrevista adaptativa con banco de preguntas, detección de preocupaciones y fases. 100 % determinista.
También ejecuta los botones y formularios «mecánicos» (detalle, comparar, favorito, sobremesa…) para ambos modos.
"""
import copy
import re

import discovery as disc
import recommendation_engine as engine
from schema import CURSOS
from taxonomy import AREA_EXAMPLES, area_label, detect_areas, detect_courses, detect_strengths, is_dont_know
from textutil import contains_any, normalize, to_number

from .names import asks_something, explicit_name_change, parse_name
from .payloads import (_budget_note, _career, _comparison_data, _profile_example, details_payload,
                       discovery_payload, family_card, family_options, family_summary, live_signals, roadmap,
                       sobremesa_form, sobremesa_result)
from .state import BACK, STATE_VERSION, btn, msg, new_state, progress, recompute_profile


MIN_TURNS, MAX_TURNS = 4, 7


QUESTION_BANK = [
    {"id": "disfrute", "dim": "interes",
     "text": "¿Qué fue lo último que hiciste que realmente disfrutaste? Cuéntamelo como se lo contarías a un amigo 🙂"},
    {"id": "horas", "dim": "interes", "text": "Cuéntame una actividad que podrías hacer durante horas sin darte cuenta."},
    {"id": "grupo", "dim": "rol", "text": "Cuando haces un trabajo grupal, ¿qué terminas haciendo normalmente?"},
    {"id": "logro", "dim": "fortaleza",
     "text": "Piensa en algo que hiciste y que te dejó orgulloso/a, en el colegio o fuera. ¿Qué pasó?"},
    {"id": "aprender", "dim": "aprendizaje",
     "text": "¿Qué haces cuando algo te interesa mucho? ¿Lo buscas en internet, lo pruebas, le preguntas a alguien…?"},
    {"id": "videos", "dim": "interes", "text": "¿Qué tipo de videos o contenido consumes más?"},
    {"id": "futuro", "dim": "valores",
     "text": "Imagina un día normal tuyo dentro de 10 años. ¿Qué tendría que pasar para que digas «me gusta mi vida»?"},
    {"id": "entorno", "dim": "entorno",
     "text": "¿Qué te dicen en tu casa o tus amigos sobre lo que podrías estudiar? ¿Y tú qué piensas?"},
]


DIM_MOTIVO = {"interes": "descubrir qué disfruta", "rol": "ver cómo actúa con otros",
              "fortaleza": "encontrar fortalezas en una experiencia real", "aprendizaje": "saber cómo aprende",
              "valores": "entender qué le importa", "entorno": "entender quién influye en su decisión"}


# Profundizar según lo que contó (ej.: «editar videos» → creatividad, narrativa, diseño, tecnología)
DEEPEN = {
    "arte_diseno": "Cuando creas algo visual, ¿qué disfrutas más: tener la idea, contar una historia con ella o que quede perfecto?",
    "tecnologia": "Cuando usas una app o un juego, ¿te preguntas cómo está hecho? ¿Alguna vez intentaste crear o cambiar algo?",
    "ingenieria": "Cuéntame la última vez que algo se malogró y tú intentaste arreglarlo. ¿Qué hiciste primero?",
    "comunicacion": "Cuando compartes algo (un video, una historia, una idea), ¿qué te gustaría que sienta la otra persona?",
    "negocios": "Si tuvieras que organizar algo grande, como un evento o una venta, ¿qué parte te tocaría a ti?",
    "salud": "Cuando alguien cercano se enferma o se lastima, ¿qué haces tú?",
    "social": "Cuando un amigo tiene un problema, ¿qué sueles hacer? ¿Te buscan para eso?",
    "ciencias": "¿Cuál fue la última vez que te preguntaste «¿por qué pasa esto?» e intentaste averiguarlo?",
    "naturaleza": "¿Qué es lo que más te gusta de estar en contacto con animales, plantas o la naturaleza?",
    "gastronomia_turismo": "Cuando cocinas o atiendes a alguien, ¿qué parte disfrutas más?",
    "deporte": "En el deporte, ¿qué disfrutas más: competir, entrenar, enseñar a otros u organizar al equipo?",
}


FINISH_WORDS = ["ya esta", "eso es todo", "listo", "ya te conte", "muestrame", "que descubriste", "nada mas"]


CONCERNS = {
    "presion_familiar": ["mi familia quiere", "mis papas quieren", "mis padres quieren", "mi mama quiere",
                         "mi papa quiere", "presion", "me obligan", "no da trabajo", "no le gusta a mi",
                         "mis papas piensan", "mis padres piensan", "mi familia piensa"],
    "miedo_error": ["miedo", "elegir mal", "equivocarme", "me equivoco", "indecis", "todos ya decidieron",
                    "confundid", "perdid", "ansiedad", "ansios", "nervios", "no se que estudiar",
                    "no se que hacer", "preocupad"],
    "economica": ["no tengo plata", "no tenemos plata", "no tengo dinero", "no tenemos dinero", "mucha plata",
                  "mucho dinero", "poca plata", "poco dinero", "no hay plata", "no hay dinero", "muy caro",
                  "caro", "no alcanza", "presupuesto", "economic", "pagar", "beca", "gratis", "barato"],
    "duracion": ["no aguanto", "muy largo", "mas corta", "mas corto", "carrera corta", "pocos anos",
                 "trabajar rapido", "trabajar pronto"],
    "roi": ["cuanto gana", "sueldo", "salario", "retorno", "trabajo estable", "da trabajo", "rentable",
            "cuanto pagan", "consigue trabajo"],
    "region": ["mi region", "mi ciudad", "provincia", "cerca de mi casa", "en mi departamento",
               "donde puedo estudiar", "en que universidad", "en que instituto"],
}


def _strip_course_names(text):
    """'Ciencia y Tecnología' o 'Educación para el Trabajo' son nombres de cursos, no intereses."""
    t = normalize(text)
    for name in sorted(CURSOS, key=len, reverse=True):
        t = t.replace(normalize(name), " ")
    return t


def analyze_answer(text, question, cfg, courses_question=False):
    cursos = detect_courses(text)
    area_text = _strip_course_names(text) if courses_question else text
    areas, kws = detect_areas(area_text)
    strengths = detect_strengths(area_text)
    valores = disc.detect_values(text)
    aprendizaje = disc.detect_learning(text)
    palabras = list(dict.fromkeys(display_word(text, k) for k in kws))
    return {"text": text, "question": question, "areas": areas, "keywords": kws, "palabras": palabras,
            "fortalezas": strengths, "cursos": cursos, "valores": valores, "aprendizaje": aprendizaje,
            "momento": ""}


ROI_EXPLICIT = ["sueldo", "salario", "cuanto gana", "cuanto pagan", "retorno", "rentable"]


def detect_concerns(text):
    t = " " + normalize(text) + " "
    found = [k for k, kws in CONCERNS.items() if contains_any(t, [normalize(w) for w in kws])]
    # "mis papás piensan que no da trabajo" es presión familiar, no una pregunta de sueldos
    if "roi" in found and "presion_familiar" in found and not contains_any(t, ROI_EXPLICIT):
        found.remove("roi")
    return found


def display_word(text, stem):
    """Palabra tal como la escribió el estudiante para una raíz ('dibuj' -> 'dibujar')."""
    first = stem.split()[0]
    for tok in re.findall(r"[\wáéíóúñü]+", text, flags=re.I):
        if normalize(tok).startswith(first):
            return tok.lower() if " " not in stem else stem
    return stem


def concern_messages(state, concerns, ctx, text=""):
    out = []
    p = state["profile"]
    in_results = state["phase"] in ("results", "share")
    for c in concerns:
        if c not in p["preocupaciones"]:
            p["preocupaciones"].append(c)
        if c == "presion_familiar":
            ex = _profile_example(ctx["perfiles"], "presion_familiar", text)
            out.append(msg("Es normal sentir presión en esta decisión; tu familia quiere lo mejor para ti 💚. "
                           "Una estrategia: conversar con datos concretos (duración, costos y salidas laborales). "
                           "Al final te prepararé un resumen para que lo compartas con ellos."
                           + (f"\n\n{ex}" if ex else "")))
        elif c == "miedo_error":
            ex = _profile_example(ctx["perfiles"], "miedo_error", text)
            text = ("Es completamente normal sentir dudas o miedo de elegir mal. Muchos estudiantes cambian de "
                    "carrera al menos una vez, y eso también es aprender. Vamos paso a paso.")
            out.append(msg(text + (f"\n\n{ex}" if ex else "")))
        elif c == "economica":
            p["preocupacion_economica"] = True
            out.append(msg("Entiendo, el dinero es una preocupación real. Voy a priorizar opciones públicas o con "
                           "pensión baja.",
                           buttons=[btn("Recalcular mis opciones", "recalc")] if in_results else None))
        elif c == "duracion":
            p["prefiere_corta"] = True
            out.append(msg("¡Buena pregunta! Hay programas técnicos más cortos (alrededor de 3 años) que también "
                           "tienen buenas salidas laborales. Los tendré en cuenta.",
                           buttons=[btn("Ver opciones más cortas", "recalc")] if in_results else None))
        elif c == "roi":
            data = [f"{r['nombre']}: ~{_career(ctx, r['id']).get('insercion_laboral_meses')} meses"
                    for r in state["recommendations"]
                    if _career(ctx, r["id"]).get("insercion_laboral_meses") is not None]
            if data:
                out.append(msg("Tiempo promedio para conseguir el primer empleo según nuestros datos:\n• "
                               + "\n• ".join(data)))
            else:
                out.append(msg("No tengo datos confiables sobre sueldos ni tiempo de inserción laboral, y prefiero "
                               "no inventarlos. Puedes consultarlo en el portal estatal “Ponte en Carrera” o con "
                               "orientadores de tu colegio."))
        elif c == "region":
            out.append(msg("Por ahora no tengo filtros por ubicación: mis recomendaciones son generales para Perú. "
                           "Te sugiero consultar con institutos y universidades de tu localidad."))
    return out


def _covered(state):
    """Qué dimensiones del estudiante ya conocemos (por lo que dijo o porque ya lo preguntamos)."""
    p = state["profile"]
    asked = set(state.get("asked") or [])
    return {
        "interes": bool(p["areas"]),
        "rol": "grupo" in asked or bool(set(p["fortalezas"]) & {"liderazgo", "organización", "trabajo en equipo"}),
        "fortaleza": len(p["fortalezas"]) >= 2 or "logro" in asked,
        "aprendizaje": bool(p.get("aprendizaje")) or "aprender" in asked,
        "valores": bool(p.get("valores")) or "futuro" in asked,
        "entorno": "entorno" in asked or "presion_familiar" in p["preocupaciones"],
    }


def candidates(state, last=None):
    """Siguientes mejores preguntas: primero profundizar en lo que acaba de contar; luego lo que falta conocer."""
    out = []
    if last and len(state.get("deepened") or []) < 2:
        for a in last.get("areas", []):
            if a in DEEPEN and a not in state["deepened"]:
                # M2: referenciar el historial acumulado de palabras, no solo la última respuesta
                # Toma hasta 2 palabras del perfil total para personalizar la pregunta
                profile_words = (state["profile"].get("palabras") or [])
                last_words = last.get("palabras") or []
                all_words = list(dict.fromkeys(last_words + [w for w in profile_words if w not in last_words]))
                word = all_words[0] if all_words else area_label(a).lower()
                # Si hay más de una palabra del historial relevante, mencionamos las dos primeras
                if len(all_words) >= 2:
                    extra = f" y «{all_words[1]}»" if all_words[1] != word else ""
                    prefix = f"Me contaste de «{word}»{extra}."
                else:
                    prefix = f"Me contaste de «{word}»."
                out.append({"id": f"deepen:{a}", "text": f"{prefix} {DEEPEN[a]}",
                            "motivo": f"profundizar en {area_label(a).lower()} a partir de lo que contó"})
                break
    cov = _covered(state)
    asked = set(state.get("asked") or [])
    for q in QUESTION_BANK:
        if q["id"] not in asked and not cov[q["dim"]]:
            out.append({"id": q["id"], "text": q["text"], "motivo": DIM_MOTIVO[q["dim"]]})
    return out[:3]


def _interview_done(state):
    turn = state.get("turn", 0)
    if turn >= MAX_TURNS:
        return True
    if turn < MIN_TURNS:
        return False
    cov = _covered(state)
    return not candidates(state) or (cov["interes"] and (cov["fortaleza"] or cov["rol"]) and cov["valores"])


def _ask_question(state, ctx, last=None, prefix=None):
    """Elige la siguiente pregunta del banco (o profundiza en lo que acaba de contar) y la hace."""
    state["phase"] = "explore"
    cands = candidates(state, last)
    if not cands:
        return _go_discover(state, ctx, prefix=prefix)
    chosen = cands[0]
    text = chosen["text"]
    if chosen["id"].startswith("deepen:"):
        state["deepened"].append(chosen["id"].split(":", 1)[1])
    else:
        state["asked"].append(chosen["id"])
    state["current_q"] = {"id": chosen["id"], "text": text}
    state["retries"] = 0
    buttons = [FINISH_BUTTON] \
        if state.get("turn", 0) >= MIN_TURNS - 1 and state["profile"]["areas"] else None
    chips = AREA_EXAMPLES[:6] if not state["profile"]["areas"] and state.get("turn", 0) == 0 else None
    out = [msg(prefix)] if prefix else []
    out.append(msg(text, buttons=buttons, chips=chips))
    return out


def _ack(ans):
    """Reflejo breve antes de la siguiente pregunta: demuestra que escuchamos (con sus palabras)."""
    if ans.get("momento"):
        return "Gracias por contarme eso, dice mucho de ti."
    if ans.get("palabras"):
        return f"¡Me gusta eso de «{ans['palabras'][0]}»!"
    if ans.get("fortalezas") or ans.get("valores"):
        return "Interesante, ahí hay algo importante sobre ti."
    return "Gracias por contarme."


def _go_discover(state, ctx, prefix=None):
    state["phase"] = "discover"
    data = discovery_payload(state)
    if not data["data"]["descubrimientos"]:
        state["phase"] = "explore"
        return [msg("Todavía no te conozco lo suficiente para contarte algo que valga la pena 🙂. "
                    "Cuéntame una actividad que disfrutes, aunque te parezca pequeña:", chips=AREA_EXAMPLES)]
    out = [msg(prefix)] if prefix else []
    buttons = [btn("Sí, me reconozco: ver opciones de estudio", "confirm_profile"),
               btn("Quiero contarte algo más", "add_more")]
    if state.get("recommendations"):
        buttons.append(btn("Volver a mis opciones", "back_to_options"))
    out.append(msg(f"Este es el resumen de tu perfil{', ' + state['name'] if state.get('name') else ''}: lo que "
                   "vi en lo que me contaste. Todavía no hablamos de carreras. ¿Te reconoces?",
                   payload=data, buttons=buttons))
    return out


def ask(state, phase, ctx, prefix=None):
    if phase == "explore":
        return _ask_question(state, ctx, prefix=prefix)
    if phase == "discover":
        return _go_discover(state, ctx, prefix=prefix)
    state["phase"] = phase
    cfg = ctx["cfg"]
    out = [msg(prefix)] if prefix else []
    if phase == "welcome":
        text = cfg.get("texto_bienvenida") or (
            "¡Hola! Soy PathFinder 🧭. Te acompaño a encontrar un punto de partida sobre qué estudiar, estés en "
            "el colegio o ya lo hayas terminado. No es un test: conversamos sobre cosas que has vivido, te cuento "
            "lo que veo en ti y después vemos caminos donde eso encaja. Unos 10 minutos.")
        out.append(msg(text, buttons=[btn("Empezar a conversar", "start")]))
    elif phase == "ask_name":
        out.append(msg("Para empezar, ¿cómo te llamas?"))
    elif phase == "ask_age":
        out.append(msg(f"¡Mucho gusto, {state['name']}! ¿Cuántos años tienes?"))
    elif phase == "edit":
        out.append(msg("Claro. Toca «No me representa» en lo que no encaje, o cuéntame algo más de ti.",
                       buttons=[btn("Contarte algo más", "add_more"), btn("Volver al resumen de mi perfil", "show_discovery")]))
    elif phase == "add_more":
        out.append(msg("Cuéntame algo más de ti que creas que no vimos: algo que disfrutes, que te salga bien o "
                       "que te importe.", chips=AREA_EXAMPLES[4:]))
    elif phase == "ask_stage":
        out.append(msg("¿Sigues en el colegio o ya lo terminaste? Así te acompaño mejor.", buttons=STAGE_BUTTONS))
    elif phase == "ask_budget":
        out.append(msg("Antes de hablar con tu familia (opcional): ¿cuánto podrían invertir al mes en tus estudios? "
                       "Así la guía muestra qué entra en su presupuesto.",
                       buttons=[btn("Hasta S/ 500", "budget", 500), btn("Hasta S/ 1000", "budget", 1000),
                                btn("Hasta S/ 2000", "budget", 2000), btn("Prefiero no decir", "budget", None)]))
    elif phase == "results":
        out += run_recommendations(state, ctx)
    elif phase == "share":
        out.append(msg("Esta es tu guía para conversar en casa. Está escrita con tus palabras: compártela, "
                       "imprímela o léanla juntos.", payload=family_summary(state, ctx)))
        rm = roadmap(state, ctx)
        # C1: mensaje de cierre inequívoco — el roadmap queda como contexto visual;
        # «Empezar de nuevo» se relega al tercer nivel jerárquico dentro de cr-closing-card.
        out.append(msg(f"Y para que esto no se quede en ideas:" if not rm.get("hoy") else None,
                       payload={"type": "roadmap", "data": rm}) if rm.get("semana") or rm.get("hoy") else None)
        pasos = (rm.get("hoy") or [])[:1] + (rm.get("semana") or [])[:1]
        nombre = state.get("name") or "estudiante"
        fav = (state.get("favorito") or {}).get("nombre")
        resumen = (f"Exploraste tus opciones y preparaste una guía para conversar con tu familia"
                   f"{' sobre ' + fav if fav else ''}.")
        out.append(msg(None, payload={"type": "closing_card",
                                      "data": {"resumen": resumen, "pasos": pasos}}))
        out = [m for m in out if m is not None]
    return out


def run_recommendations(state, ctx):
    """Caminos compatibles del motor determinista (modo básico)."""
    result = engine.generate_recommendations(state["profile"], ctx["carreras"], ctx["cfg"])
    if result["status"] == "sin_datos":
        state["phase"] = "no_data"
        return [msg("Todavía no se han cargado las carreras en el sistema 🙈. El equipo debe completarlas en el "
                    "panel de administración. Vuelve a intentarlo en un momento.",
                    buttons=[btn("Reintentar", "show_results")])]
    if result["status"] == "info_insuficiente":
        state["phase"] = "add_more"
        return [msg("Aún no te conozco lo suficiente para mostrarte opciones de estudio (y no quiero darte opciones "
                    "genéricas). ¿Me cuentas al menos una actividad que disfrutes? Por ejemplo:",
                    chips=AREA_EXAMPLES)]
    intro = ("Estas opciones de estudio coinciden con lo que me contaste. Son para explorar: la decisión "
             "es tuya.")
    if result["filtro_presupuesto"] is not None or result["filtro_economico"]:
        intro += " Primero van las que se ajustan a tu presupuesto."
    if result["fuera_de_presupuesto"]:
        intro += " Alguna lo supera: revisa si tiene opción pública."
    return present_recommendations(state, ctx, result["recommendations"], intro)


def present_recommendations(state, ctx, recs, intro, porque=None):
    """Tarjetas de caminos (las usan el agente y las reglas). `porque`: {id: explicación de la IA}."""
    state["phase"] = "results"
    porque = porque or {}
    for r in recs:
        c = _career(ctx, r["id"])
        r["tarjeta_familia"] = family_card(c, ctx["carreras"])
        r["evidencia"] = engine.evidence(c, state["answers"])
        r["senales"] = len({s for e in r["evidencia"] for s in e["senales"]})
        r["porque"] = porque.get(r["id"]) or disc.why_text(r["nombre"], r["evidencia"])
        if r["id"] in porque:
            r["porque_ia"] = True
        r["favorito"] = bool(state.get("favorito") and state["favorito"]["id"] == r["id"])
    # se guarda también el «porque» para volver a mostrar EXACTAMENTE las mismas opciones sin recalcular
    state["recommendations"] = [{"id": r["id"], "nombre": r["nombre"], "compatibilidad": r["compatibilidad"],
                                 "score": r["score"], "tipo": r["tipo"], "duracion_anios": r["duracion_anios"],
                                 "pension_min": r["pension_min"], "pension_max": r["pension_max"],
                                 "porque": r["porque"], "porque_ia": bool(r.get("porque_ia"))} for r in recs]
    # F2: el mensaje de familia se elimina de aquí; solo aparece al llegar al paso 5 o por acción explícita.
    # El botón de familia sigue disponible vía OPTIONS_BUTTONS o por el handler 'family_prep'.
    return [msg(intro, payload={"type": "recommendations", "data": recs}, buttons=OPTIONS_BUTTONS)]


def show_saved_options(state, ctx, prefix="Estas son tus opciones de estudio."):
    """«Volver a mis opciones»: las mismas opciones ya calculadas (sin llamar a Gemini ni recalcular)."""
    saved = state.get("recommendations") or []
    if not saved:
        return ask(state, "results", ctx)
    recs = []
    for s in saved:
        c = _career(ctx, s["id"])
        if not c:
            continue
        r = engine.recommendation_for(c, state["profile"], ctx["cfg"])
        r["compatibilidad"] = s["compatibilidad"]
        recs.append(r)
    porque = {s["id"]: s["porque"] for s in saved if s.get("porque_ia") and s.get("porque")}
    out = present_recommendations(state, ctx, recs, prefix, porque=porque)
    for r, s in zip(out[0]["payload"]["data"], saved):
        if s.get("porque") and not s.get("porque_ia"):
            r["porque"] = s["porque"]
    return out


PRIORITY_TEXT = {"costo": "pagar menos", "duracion": "terminar rápido",
                 "compatibilidad": "hacer lo que más te gusta"}
FINISH_BUTTON = btn("Ver el resumen de mi perfil", "finish_explore")
# F2+F3: acción principal: comparar. El paso familiar se ofrece al final, con menor jerarquía.
OPTIONS_BUTTONS = [btn("Comparar estas opciones", "compare"),
                   btn("Conversar en familia sobre esto →", "family_prep")]
# F5: botón de familia disponible para usarlo desde el paso 5 o desde el handler de ask_budget
FAMILY_INTRO = btn("👨‍👩‍👧 Conversar con mi familia sobre esto", "family_prep")


STAGE_BUTTONS = [btn("📚 Sigo en el colegio", "stage", "escolar"), btn("🎓 Ya terminé el colegio", "stage", "egresado")]


def detect_stage(text):
    t = " " + normalize(text) + " "
    if contains_any(t, ["termine", "egrese", "egresad", "ya acabe", "acabe el colegio", "sali del colegio",
                        "ya sali", "ya no estoy", "trabajo", "preu", "academia", "postul", "ya termin"]):
        return "egresado"
    if contains_any(t, ["colegio", "secundaria", "quinto", "cuarto", "5to", "4to", "estudio", "sigo", "todavia",
                        "aun ", "escolar"]):
        return "escolar"
    return None


def _set_stage(state, etapa, ctx):
    state["etapa"] = etapa
    prefix = ("¡Genial! Acabas de dar un paso grande. " if etapa == "egresado" else "¡Genial! ") + \
        "No hay respuestas correctas: cuéntame como si conversáramos."
    return ask(state, "explore", ctx, prefix=prefix)


def handle(state, message=None, action=None, value=None, ctx=None):
    # un estado de una versión anterior (cuestionario fijo) no es compatible: empezamos de nuevo
    if state and state.get("version") != STATE_VERSION:
        state, action = None, "init"
    state = copy.deepcopy(state) if state else new_state()
    out = []
    text = (message or "").strip()

    if action in ("init", "restart"):
        state = new_state()
        return _resp(state, ask(state, "welcome", ctx), ctx)
    if action == "back" or (text and normalize(text) in ("atras", "volver", "regresar")):
        prev = BACK.get(state["phase"], state["phase"])
        return _resp(state, ask(state, prev, ctx, prefix="Volvamos un paso."), ctx)

    if text and not action and wants_name_change(state, text):
        return _resp(state, change_name(state, text), ctx)
    if text and state["phase"] not in ("ask_name", "ask_age"):
        out += concern_messages(state, detect_concerns(text), ctx, text)

    if action:
        out += _handle_action(state, action, value, ctx)
    elif text:
        out += _handle_text(state, text, ctx, had_concern=bool(out))
    return _resp(state, out, ctx)


def _set_phase(state, phase):
    state["phase"] = phase
    return []


def wants_name_change(state, text):
    """Pide explícitamente que lo llamemos distinto («me llamo…», «llámame…») después de haber dado su nombre."""
    if state.get("phase") in ("welcome", "ask_name") or not state.get("name"):
        return False
    new = explicit_name_change(text)
    return bool(new) and new != state["name"]


def change_name(state, text):
    # el nombre anterior se recuerda solo para seguir ocultándolo al armar las solicitudes a Gemini
    state["nombres_previos"] = [*(state.get("nombres_previos") or []), state["name"]][-3:]
    state["name"] = explicit_name_change(text)
    out = [msg(f"¡Listo! Desde ahora te llamo {state['name']}. Sigamos donde estábamos.")]
    q = (state.get("current_q") or {}).get("text")
    if state["phase"] in ("explore", "add_more") and q:
        out.append(msg(q))
    return out


def _resp(state, messages, ctx=None):
    return {"state": state, "messages": messages, "progress": progress(state), "senales": live_signals(state)}


def _handle_action(state, action, value, ctx):
    if action == "start":
        return ask(state, "ask_name", ctx)
    if action == "age_continue":
        return ask(state, "ask_stage", ctx, prefix="¡Genial, sigamos! Igual puede servirte como referencia.")
    if action == "stage":
        return _set_stage(state, value if value in ("escolar", "egresado") else "escolar", ctx)
    if action == "general_tips":
        return [msg("Algunas ideas generales: 1) anota qué actividades disfrutas, 2) conversa con personas que "
                    "trabajan en lo que te interesa, 3) visita ferias vocacionales, 4) habla con el orientador "
                    "de tu colegio.", buttons=[btn("Continuar de todos modos", "age_continue")])]
    if action == "finish_explore":
        return _go_discover(state, ctx, prefix="¡Gracias por contarme todo esto!")
    if action == "show_discovery":
        return _go_discover(state, ctx)
    if action == "reject_discovery":
        if value and value not in state["descartados"]:
            state["descartados"].append(value)
            if value.startswith("p:"):
                concern = value[2:]
                if concern in state["profile"]["preocupaciones"]:
                    state["profile"]["preocupaciones"].remove(concern)
                if concern == "economica":
                    state["profile"]["preocupacion_economica"] = False
                if concern == "duracion":
                    state["profile"]["prefiere_corta"] = False
            recompute_profile(state)
        return _go_discover(state, ctx, prefix="Gracias por decírmelo. Lo quité: tú te conoces mejor que nadie.")
    if action == "confirm_profile":
        return ask(state, "results", ctx, prefix="¡Qué bueno que te reconozcas! Ahora sí, veamos caminos donde "
                                                 "eso encaja.")
    if action in ("edit_profile", "add_more", "redo"):
        return ask(state, "add_more", ctx)
    if action == "budget":
        state["profile"]["presupuesto"] = to_number(value) if value is not None else None
        state["budget_asked"] = True
        if not state["recommendations"]:
            return ask(state, "results", ctx)
        return ask(state, "share", ctx, prefix=_budget_note(state, ctx))
    if action in ("show_results", "recalc"):
        prefix = "Recalculé tus caminos con lo que me contaste." if action == "recalc" else None
        return ask(state, "results", ctx, prefix=prefix)
    if action == "details":
        return _details(state, value, ctx)
    if action == "compare":
        state["phase"] = "results"
        if not state["recommendations"]:
            return [msg("Primero necesito tus opciones de estudio.", buttons=[btn("Ver mis opciones de estudio", "show_results")])]
        return [msg("Tus opciones lado a lado, con datos referenciales del catálogo. Debajo de cada una verás qué "
                    "tiene a favor y en contra frente a las demás.",
                    payload={"type": "comparison", "data": _comparison_data(state, ctx)},
                    buttons=[btn("Volver a mis opciones", "back_to_options")])]
    if action == "back_to_options":
        return show_saved_options(state, ctx)
    if action == "priorities":
        state["priorities"] = value or {}
        fit = engine.best_fit(state["recommendations"], state["priorities"])
        data = _comparison_data(state, ctx)
        data["ajuste"] = fit
        if not fit["mejor"]:
            return [msg("Primero necesito tus opciones de estudio.")]
        top = max(state["priorities"], key=state["priorities"].get) if state["priorities"] else None
        motivo = PRIORITY_TEXT.get(top, fit["motivo"])
        return [msg(f"Si lo que más te importa es {motivo}, la opción que mejor se ajusta según los datos del "
                    f"catálogo es **{fit['mejor']['nombre']}**. "
                    "Es un dato para pensar, no una decisión: puedes cambiar tu prioridad cuando quieras.",
                    payload={"type": "comparison", "data": data},
                    buttons=[btn(f"⭐ Marcar {fit['mejor']['nombre']} como favorita", "favorite", fit["mejor"]["id"]),
                             btn("Volver a mis opciones", "back_to_options"),
                             btn("👨‍👩‍👧 Preparar la conversación en casa", "family_prep")])]
    if action == "share":
        # la pregunta de dinero vive en el acto familiar (no corta el momento de «¿te reconoces?»)
        if not state.get("budget_asked") and not state.get("familia") and state["profile"]["presupuesto"] is None \
                and state["recommendations"]:
            return ask(state, "ask_budget", ctx)
        return ask(state, "share", ctx)
    if action == "favorite":
        c = _career(ctx, value)
        if not c:
            return [msg("No encontré esa opción en el catálogo.")]
        state["favorito"] = {"id": c["id"], "nombre": c.get("nombre"), "frase": None}
        state["phase"] = "why_fav"
        # M5: aclarar que marcar favorita no implica decidir, solo ayuda a preparar la conversación familiar
        return [msg(f"⭐ Marcaste **{c.get('nombre')}** como favorita. "
                    "Eso no significa que la elegiste: es para que la guía familiar tenga un punto de partida. "
                    "En una frase: ¿por qué te importa?",
                    buttons=[btn("Prefiero no escribirlo", "fav_skip")])]
    if action == "fav_skip":
        state["phase"] = "share"
        return family_options(state)
    if action == "family_prep":
        if not state["recommendations"]:
            return [msg("Primero necesito tus opciones de estudio.")]
        if not state.get("favorito"):
            return [msg("¿Cuál de tus opciones te entusiasma más? Con esa preparamos la conversación con tu familia.",
                        buttons=[btn(f"⭐ {r['nombre']}", "favorite", r["id"]) for r in state["recommendations"]])]
        state["phase"] = "share"
        return family_options(state)
    if action == "sobremesa":
        if not state["recommendations"]:
            return [msg("Primero necesito tus caminos compatibles.")]
        state["phase"] = "sobremesa"
        return [sobremesa_form(state, ctx)]
    if action == "sobremesa_result":
        state["phase"] = "sobremesa"
        return sobremesa_result(state, ctx, value)
    return [msg("No entendí esa opción, ¿lo intentamos de nuevo?")]


def _details(state, cid, ctx):
    """Detalle de una opción: datos del catálogo, por qué podría encajar, ventajas, desafíos y siguiente paso."""
    c = _career(ctx, cid)
    if not c:
        return [msg("No encontré esa opción en el catálogo.")]
    if cid not in state["viewed"]:
        state["viewed"].append(cid)
    saved = next((r for r in state.get("recommendations") or [] if r["id"] == cid), None)
    encaje = None
    if saved:
        ev = engine.evidence(c, state["answers"])
        encaje = {"porque": saved.get("porque") or disc.why_text(c.get("nombre"), ev),
                  "porque_ia": bool(saved.get("porque_ia")), "evidencia": ev}
    payload = details_payload(c, ctx["carreras"], encaje=encaje)
    fav = state.get("favorito") and state["favorito"]["id"] == cid
    back = btn("Volver a mis opciones", "back_to_options") if state.get("recommendations") else None
    buttons = ([] if fav else [btn("⭐ Marcar como favorita", "favorite", cid)]) + ([back] if back else [])
    out = [msg(f"Detalles de **{c.get('nombre')}**:", payload=payload, buttons=buttons or None)]
    if len(state["viewed"]) >= 2 and not state["compare_offered"] and len(state.get("recommendations") or []) >= 2:
        state["compare_offered"] = True
        out.append(msg("Ya viste los detalles de más de una opción. ¿Quieres compararlas lado a lado?",
                       buttons=[btn("Comparar mis opciones", "compare"), btn("Ahora no, volver a mis opciones", "back_to_options")]))
    return out


def _handle_text(state, text, ctx, had_concern=False):
    phase = state["phase"]
    cfg = ctx["cfg"]

    if phase == "welcome":
        # M1: captura natural nombre+edad en un solo mensaje («Hola, soy Ana de 16, estoy en 5to»)
        name = parse_name(text, allow_bare=False)
        age_match = re.search(r"\b(\d{1,2})\s*(?:años?|anos?|a[ñn]os?)\b", text, re.IGNORECASE) if name else None
        if name and age_match:
            state["name"] = name
            age = int(age_match.group(1))
            state["age"] = age
            lo, hi = int(ctx["cfg"].get("edad_min") or 15), int(ctx["cfg"].get("edad_max") or 17)
            if age < lo or age > hi:
                state["phase"] = "age_out"
                return [msg(f"¡Mucho gusto, {name}! PathFinder está diseñado para estudiantes de {lo} a {hi} años, "
                            "pero igual puedo darte orientación general.",
                            buttons=[btn("Continuar de todos modos", "age_continue"),
                                     btn("Ver consejos generales", "general_tips")])]
            return ask(state, "ask_stage", ctx, prefix=f"¡Mucho gusto, {name}!")
        if name:
            state["name"] = name
            return ask(state, "ask_age", ctx)
        if asks_something(text):
            return [msg("¡Claro! Enseguida vemos tu duda. Antes, para conocerte: ¿cómo te llamas?")] \
                + _set_phase(state, "ask_name")
        return ask(state, "ask_name", ctx)

    if phase == "ask_name":
        name = parse_name(text)
        if not name:
            if asks_something(text):
                return [msg("¡Claro! Enseguida vemos tu duda. Antes, ¿cómo te llamas? Escribe solo tu nombre, "
                            "por ejemplo: Rodrigo.")]
            return [msg("No estoy seguro de haber entendido tu nombre 🙂. ¿Cómo te llamo? Escribe solo tu nombre, "
                        "por ejemplo: Rodrigo o Ana María.")]
        state["name"] = name
        # M1: si el estudiante también incluyó la edad («soy Ana de 16 años»), la captamos aquí y saltamos a etapa
        age_match = re.search(r"\b(\d{1,2})\s*(?:años?|anos?|a[ñn]os?)\b", text, re.IGNORECASE)
        if age_match:
            age = int(age_match.group(1))
            lo, hi = int(cfg.get("edad_min") or 15), int(cfg.get("edad_max") or 17)
            state["age"] = age
            if age < lo or age > hi:
                state["phase"] = "age_out"
                return [msg(f"¡Mucho gusto, {name}! PathFinder está diseñado para estudiantes de {lo} a {hi} años, "
                            "pero igual puedo darte orientación general.",
                            buttons=[btn("Continuar de todos modos", "age_continue"),
                                     btn("Ver consejos generales", "general_tips")])]
            return ask(state, "ask_stage", ctx, prefix=f"¡Mucho gusto, {name}!")
        return ask(state, "ask_age", ctx)

    if phase in ("ask_age", "age_out"):
        m = re.search(r"\d{1,2}", text)
        if not m:
            return [msg("¿Cuántos años tienes? Escríbelo con números, por ejemplo 16.")]
        age = int(m.group())
        state["age"] = age
        lo, hi = int(cfg.get("edad_min") or 15), int(cfg.get("edad_max") or 17)
        if age < lo or age > hi:
            state["phase"] = "age_out"
            return [msg(f"PathFinder está diseñado para estudiantes de {lo} a {hi} años, pero igual puedo darte "
                        "orientación general.",
                        buttons=[btn("Continuar de todos modos", "age_continue"),
                                 btn("Ver consejos generales", "general_tips")])]
        return ask(state, "ask_stage", ctx)

    if phase == "ask_stage":
        etapa = detect_stage(text)
        if not etapa:
            return [msg("¿Sigues en el colegio o ya lo terminaste? Toca una opción 🙂", buttons=STAGE_BUTTONS)]
        return _set_stage(state, etapa, ctx)

    if phase in ("explore", "add_more"):
        return _explore_turn(state, text, ctx, had_concern)

    if phase in ("discover", "edit"):
        t = normalize(text)
        if t.startswith(("si", "ok", "de acuerdo", "esta bien", "correcto", "claro", "ya", "dale", "listo")):
            return _handle_action(state, "confirm_profile", None, ctx)
        if t.startswith("no") or "cambiar" in t:
            return ask(state, "edit", ctx)
        ans = analyze_answer(text, "comentario", cfg)
        if not any(ans[k] for k in ("areas", "keywords", "fortalezas", "valores", "aprendizaje")) and not had_concern:
            return [msg("¿Te reconoces en lo que vi? Puedes tocar «Sí, ese soy yo», marcar «No me representa» "
                        "en lo que no encaje o contarme algo más de ti.")]
        state["answers"][f"extra{len(state['answers'])}"] = ans
        recompute_profile(state)
        return _go_discover(state, ctx, prefix="Lo sumé a lo que sé de ti.")

    if phase == "ask_budget":
        if is_dont_know(text) or "prefiero" in normalize(text):
            return _handle_action(state, "budget", None, ctx)
        m = re.search(r"\d[\d.,]*", text)
        if m:
            return _handle_action(state, "budget", to_number(m.group()), ctx)
        if had_concern:
            return _handle_action(state, "budget", None, ctx)
        return [msg("Puedes escribir un monto aproximado (por ejemplo 800) o elegir una opción.",
                    buttons=[btn("Prefiero no decir", "budget", None)])]

    if phase == "why_fav" and state.get("favorito"):
        state["favorito"]["frase"] = text[:200]
        state["phase"] = "share"
        return family_options(state, prefix="Gracias. Esa frase va a pesar mucho en la conversación 💪")

    if phase in ("results", "no_data", "share", "sobremesa", "why_fav"):
        return _free_question(state, text, ctx, had_concern)
    return [msg("Cuéntame un poco más 🙂")]


def _explore_turn(state, text, ctx, had_concern):
    """Un turno de la entrevista: escuchar → interpretar → decidir si profundizar, preguntar otra cosa o
    mostrar lo descubierto."""
    phase = state["phase"]
    t = normalize(text)
    if (phase == "explore" and state.get("turn", 0) >= 3 and len(t) < 40
            and contains_any(" " + t + " ", FINISH_WORDS)):
        return _go_discover(state, ctx, prefix="¡Gracias por contarme todo esto!")
    q = state.get("current_q") or {}
    ans = analyze_answer(text, q.get("text") or "Cuéntame algo de ti", ctx["cfg"])
    nothing = not any(ans[k] for k in ("areas", "keywords", "fortalezas", "cursos", "valores", "aprendizaje"))
    dont_know = is_dont_know(text)

    # sin ningún interés todavía: no avanzamos, ayudamos con ejemplos (máx. 2 veces)
    if (dont_know or nothing) and not state["profile"]["areas"] and state.get("retries", 0) < 2:
        state["retries"] = state.get("retries", 0) + 1
        if had_concern:
            return [msg("Cuando te sientas listo/a, cuéntame alguna actividad que disfrutes. Por ejemplo:",
                        chips=AREA_EXAMPLES)]
        return [msg("¡No te preocupes! A muchos les pasa. Piensa en lo que haces cuando nadie te pide nada. "
                    "¿Alguna de estas se parece a ti?", chips=AREA_EXAMPLES)]

    if not dont_know:
        state["turn"] = state.get("turn", 0) + 1
        state["answers"][f"t{state['turn']}"] = {**ans, "qid": q.get("id")}
        recompute_profile(state)
    else:
        state["turn"] = state.get("turn", 0) + 1  # una pregunta sin respuesta también cuenta: pasamos a otra

    if phase == "add_more":
        return _go_discover(state, ctx, prefix="¡Gracias! Lo sumé a lo que sé de ti.")
    if _interview_done(state):
        return _go_discover(state, ctx, prefix="¡Gracias por contarme todo esto!")
    prefix = "¡Tranqui! Pasemos a otra cosa." if dont_know else (None if had_concern else _ack(ans))
    return _ask_question(state, ctx, last=None if dont_know else ans, prefix=prefix)


def _free_question(state, text, ctx, had_concern):
    t = normalize(text)
    if state["phase"] == "no_data":
        return ask(state, "results", ctx)
    for r in state["recommendations"]:
        if r.get("nombre") and normalize(r["nombre"]) in t:
            return _details(state, r["id"], ctx)
    if "compar" in t:
        return _handle_action(state, "compare", None, ctx)
    if "familia" in t or "compart" in t or "resumen" in t:
        return ask(state, "share", ctx)
    if had_concern:
        return []
    if any(w in t for w in ("que significa", "que es", "no entiendo")):
        return [msg("¡Buena pregunta! Dime qué palabra no entendiste y te la explico con un ejemplo. Por ejemplo: "
                    "“pensión” es lo que se paga cada mes, como una mensualidad del celular pero para estudiar.")]
    return [msg("Puedo mostrarte los detalles de cualquiera de tus opciones, compararlas o preparar un resumen para tu familia.",
                buttons=[btn(f"Ver detalles de {r['nombre']}", "details", r["id"]) for r in state["recommendations"][:3]]
                + [btn("Comparar mis opciones", "compare")])]
