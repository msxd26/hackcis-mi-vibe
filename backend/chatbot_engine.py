"""Motor conversacional de PathFinder (máquina de estados).

Flujo en 4 actos: 1) me escucha (conversación adaptativa) → 2) me descubro (momentos + retrato)
→ 3) exploro caminos (por qué tú, cómo sería tu vida, reality check, career GPS)
→ 4) converso en casa (presupuesto, modo sobremesa, guía familiar y próximos pasos).

El servidor es *stateless*: el navegador envía el estado completo en cada turno y
lo guarda en localStorage. Así no se almacenan datos personales en el servidor.
"""
import copy
import re

import discovery as disc
import llm
import recommendation_engine as engine
from schema import CURSOS
from taxonomy import AREA_EXAMPLES, area_label, detect_areas, detect_courses, detect_strengths, is_dont_know
from textutil import contains_any, normalize, to_number

STATE_VERSION = 2
STEPS = ["Conociéndote", "Conversemos", "Lo que vi en ti", "Tus caminos", "En familia"]
PHASE_STEP = {
    "welcome": 1, "ask_name": 1, "ask_age": 1, "age_out": 1,
    "explore": 2, "add_more": 2,
    "discover": 3, "edit": 3,
    "results": 4, "no_data": 4,
    "ask_budget": 5, "share": 5, "why_fav": 5, "sobremesa": 5,
}
BACK = {"ask_age": "ask_name", "age_out": "ask_age", "explore": "ask_age", "add_more": "discover",
        "discover": "explore", "edit": "discover", "ask_budget": "results",
        "results": "discover", "no_data": "discover", "share": "results", "why_fav": "results",
        "sobremesa": "results"}

# ---------------------------------------------------------------- entrevista adaptativa
# No hay cuestionario fijo: el motor elige la siguiente mejor pregunta según lo que falta descubrir
# (dimensiones) y profundiza en lo que el estudiante acaba de contar. La IA, si está activa, elige
# entre estas candidatas y las reformula con sus palabras; nunca inventa el tema.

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


def new_state():
    return {
        "version": STATE_VERSION, "phase": "welcome", "name": None, "age": None, "answers": {},
        "profile": {"areas": [], "keywords": [], "fortalezas": [], "cursos": [], "valores": [], "aprendizaje": [],
                    "presupuesto": None, "preocupacion_economica": False, "prefiere_corta": False,
                    "preocupaciones": []},
        "recommendations": [], "viewed": [], "priorities": None, "compare_offered": False,
        "retries": 0, "favorito": None, "familia": None, "budget_asked": False,
        # entrevista adaptativa
        "turn": 0, "asked": [], "deepened": [], "current_q": None, "descartados": [],
    }


def msg(text, buttons=None, payload=None, chips=None):
    m = {"text": text}
    if buttons:
        m["buttons"] = buttons
    if chips:
        m["chips"] = chips
    if payload:
        m["payload"] = payload
    return m


def btn(label, action, value=None):
    b = {"label": label, "action": action}
    if value is not None:
        b["value"] = value
    return b


def progress(state):
    step = PHASE_STEP.get(state["phase"], 1)
    return {"step": step, "total": len(STEPS), "label": STEPS[step - 1], "steps": STEPS}


# ---------------------------------------------------------------- perfil

PROFILE_LISTS = ("areas", "keywords", "fortalezas", "cursos", "palabras", "valores", "aprendizaje")


def recompute_profile(state):
    """El perfil es la suma de lo que dijo, menos lo que el estudiante dijo «esto no soy yo»."""
    p = state["profile"]
    collected = {k: [] for k in PROFILE_LISTS}
    for ans in state["answers"].values():
        for k in PROFILE_LISTS:
            collected[k] += ans.get(k) or []
    rejected = set(state.get("descartados") or [])
    prefix = {"fortalezas": "f:", "valores": "v:", "aprendizaje": "a:"}
    for k in PROFILE_LISTS:
        vals = list(dict.fromkeys(collected[k]))
        if k in prefix:
            vals = [v for v in vals if prefix[k] + v not in rejected]
        p[k] = vals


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
    momento = ""
    ai = llm.extract_profile(cfg, text, question)
    if ai:
        areas = list(dict.fromkeys(areas + ai["areas"]))
        kws = list(dict.fromkeys(kws + ai["keywords"]))
        strengths = list(dict.fromkeys(strengths + ai["fortalezas"]))
        valores = list(dict.fromkeys(valores + ai.get("valores", [])))
        momento = ai.get("momento") or ""
    palabras = list(dict.fromkeys(display_word(text, k) for k in kws))
    return {"text": text, "question": question, "areas": areas, "keywords": kws, "palabras": palabras,
            "fortalezas": strengths, "cursos": cursos, "valores": valores, "aprendizaje": aprendizaje,
            "momento": momento, "_ia": bool(ai)}


def discovery_payload(state):
    """Acto 2: primero los momentos (la historia), después el retrato. Sin carreras ni preocupaciones:
    los miedos se conversan en familia (acto 4), no se mezclan con «esto eres tú»."""
    infl = disc.influences(state)
    return {"type": "discovery",
            "data": {"nombre": state.get("name"),
                     "descubrimientos": [d for d in disc.discoveries(state) if d["tipo"] != "preocupacion"],
                     "momentos": disc.moments(state),
                     "voz": infl["lectura"] if infl else None}}


# ---------------------------------------------------------------- preocupaciones (Req 7)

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


# palabras para encontrar en manantial-perfiles.csv un perfil con la misma preocupación
CONCERN_MATCH = {
    "miedo_error": ["elegir mal", "todos ya decidieron", "no saber", "equivoc"],
    "presion_familiar": ["presion familiar", "en casa piensen", "familia"],
    "economica": ["cara", "pagar", "pension", "costo", "dinero"],
    "duracion": ["carrera larga", "aguantara"],
    "region": ["en su ciudad", "cerca de casa", "mudarse"],
}


def _content_words(text):
    return {w for w in re.findall(r"[a-z]+", normalize(text)) if len(w) > 3}


def _profile_example(perfiles, concern, student_text=""):
    """Ejemplo breve de otro perfil real (Req 7.2). Usa el testimonio si existe; si no, su preocupación.
    Entre los perfiles con la misma preocupación elige el que más palabras comparte con lo que dijo el estudiante."""
    words = [normalize(w) for w in CONCERN_MATCH.get(concern, [])]
    said = _content_words(student_text)
    best, best_overlap = None, -1
    for p in perfiles:
        text = normalize(p.get("testimonio") or p.get("preocupacion") or "")
        if not text or (words and not any(w in text for w in words)):
            continue
        overlap = len(said & _content_words(text))
        if overlap > best_overlap:
            best, best_overlap = p, overlap
    if best is None:
        return None
    p = best
    quien = p.get("nombre") or "otro/a estudiante"
    if p.get("edad"):
        quien += f" de {p['edad']} años"
    if p.get("ciudad"):
        quien += f" de {p['ciudad']}"
    if p.get("testimonio"):
        return f"Por ejemplo, {quien} nos contó: “{p['testimonio']}”"
    return f"No eres la única persona: a {quien} también le preocupaba “{p['preocupacion']}”."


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
            out.append(msg("Entiendo, el dinero es una preocupación real. Voy a priorizar opciones con pensión "
                           "baja, públicas o con becas.",
                           buttons=[btn("Recalcular mis caminos", "recalc")] if in_results else None))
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


# ---------------------------------------------------------------- helpers de datos

def _career(ctx, cid):
    return next((c for c in ctx["carreras"] if c.get("id") == cid), {}) or {}


def _money(v):
    if v is None:
        return "—"
    return f"S/ {v:,.0f}".replace(",", " ")


def _cost_range(lo, hi):
    if lo is None and hi is None:
        return "Dato no disponible"
    if lo == hi or hi is None:
        return _money(lo)
    return f"{_money(lo)} – {_money(hi)}"


def _num(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _join(items):
    items = [str(i) for i in items if i]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


def family_card(c, carreras):
    """«Para convencer a tus papás» (spec-req AC6): máx. 3 frases, SOLO con datos cargados (Req 10)."""
    frases = []
    if c.get("insercion_laboral_meses") is not None:
        frases.append(f"En promedio, se consigue el primer empleo en unos {_num(c['insercion_laboral_meses'])} meses.")
    salidas = (c.get("salidas_laborales") or [])[:3]
    if salidas:
        frases.append(f"Tiene salidas laborales concretas, como {_join(salidas).lower()}.")
    if c.get("opcion_publica") == "Sí" or c.get("pension_mensual_min_soles_ref") == 0:
        frases.append("Hay opción pública, así que el costo puede ser bajo o incluso cero.")
    elif c.get("becas"):
        frases.append(f"Existen becas, por ejemplo: {c['becas']}.")
    dur = c.get("duracion_anios")
    if c.get("tipo") == "Programa técnico" and dur is not None and dur <= 3:
        frases.append(f"Es un programa técnico de {_num(dur)} años: puedo empezar a trabajar antes.")
    elif c.get("tipo") == "Carrera universitaria":
        area = normalize(c.get("area") or "")
        alt = next((x for x in carreras if x.get("id") != c.get("id") and x.get("tipo") == "Programa técnico"
                    and area and normalize(x.get("area") or "") == area), None)
        if alt:
            d = alt.get("duracion_anios")
            frases.append(f"Si prefieren algo más corto, en la misma área existe {alt.get('nombre')}"
                          + (f" ({_num(d)} años)" if d is not None else "") + ".")
    return " ".join(frases[:3]) or ("Revisemos juntos sus requisitos, costos y salidas laborales "
                                     "para decidir con datos.")


def _fill(items, carrera):
    return [str(t).replace("{carrera}", carrera) for t in (items or []) if t]


def roadmap(state, ctx):
    """Roadmap emocional HOY / ESTA SEMANA / ESTE MES (spec-req AC5). Textos editables en /admin."""
    cfg = ctx["cfg"]
    recs = state["recommendations"]
    carrera = recs[0]["nombre"] if recs else "tus caminos"
    hoy = _fill(cfg.get("roadmap_hoy"), carrera)
    semana = _fill(cfg.get("roadmap_semana"), carrera)
    mes = _fill(cfg.get("roadmap_mes"), carrera)
    p = state["profile"]
    variante = None
    fav = state.get("favorito")
    if fav:
        hoy.insert(0, f"Cuéntale a tu familia por qué te entusiasma {fav['nombre']}"
                   + (f": “{fav['frase']}”" if fav.get("frase") else ""))
    if p.get("prefiere_corta") and recs:
        alt = _short_alternative(_career(ctx, recs[0]["id"]), ctx["carreras"])
        if alt:
            semana.insert(0, f"Compara {carrera} con {alt.get('nombre')}, que dura menos")
    if "presion_familiar" in p["preocupaciones"] and cfg.get("roadmap_familiar"):
        hoy.insert(1 if fav else 0, _fill([cfg["roadmap_familiar"]], carrera)[0])
        variante = "familiar"
    if p.get("preocupacion_economica") and cfg.get("roadmap_economica"):
        paso = _fill([cfg["roadmap_economica"]], carrera)[0]
        becas = [_career(ctx, r["id"]).get("becas") for r in recs if _career(ctx, r["id"]).get("becas")]
        if becas:
            paso += f" (por ejemplo: {becas[0]})"
        semana.insert(0, paso)
        variante = variante or "economica"
    if "miedo_error" in p["preocupaciones"] and cfg.get("roadmap_indeciso"):
        semana.insert(0, _fill([cfg["roadmap_indeciso"]], carrera)[0])
        variante = variante or "indeciso"
    return {"hoy": hoy[:2], "semana": semana[:2], "mes": mes[:2], "tip": cfg.get("roadmap_tip") or "",
            "variante": variante}


def roadmap_text(rm):
    lines = ["MIS PRÓXIMOS PASOS"]
    for label, key in (("HOY", "hoy"), ("ESTA SEMANA", "semana"), ("ESTE MES", "mes")):
        if rm[key]:
            lines.append(f"• {label}: " + " / ".join(rm[key]))
    if rm.get("tip"):
        lines.append(f"Tip: {rm['tip']}")
    return lines


def details_payload(c, carreras=None):
    lo, hi = c.get("pension_mensual_min_soles_ref"), c.get("pension_mensual_max_soles_ref")
    costo = {"rango": _cost_range(lo, hi), "examen_admision": c.get("examen_admision"),
             "costos_adicionales": c.get("costos_adicionales"), "ejemplos": c.get("ejemplos_instituciones")}
    if lo is not None and hi is not None and lo != hi:
        costo["explicacion"] = ("Los precios varían según la institución: las públicas suelen costar menos (o nada) "
                                "y las privadas más." + (" Una opción gratuita o pública existe." if lo == 0 else ""))
    return {
        "type": "details",
        "data": {
            "id": c.get("id"), "nombre": c.get("nombre"), "tipo": c.get("tipo"), "area": c.get("area"),
            "requisitos": c.get("requisitos") or [],
            "duracion": f"{c['duracion_anios']} años" if c.get("duracion_anios") is not None else "Dato no disponible",
            "costo": costo,
            "salidas": (c.get("salidas_laborales") or [])[:5],
            "opcion_publica": c.get("opcion_publica"), "becas": c.get("becas"),
            "vida": disc.career_life(c),
            "reality": disc.reality_check(c),
            "gps": disc.career_gps(c, carreras or []),
        },
    }


def _budget_note(state, ctx):
    """Tras la pregunta de presupuesto (acto 4): ¿el camino favorito entra en lo que pueden invertir?"""
    budget = state["profile"]["presupuesto"]
    c = favorite_career(state, ctx)
    lo = c.get("pension_mensual_min_soles_ref") if c else None
    if budget is None or lo is None:
        return None
    if lo <= budget:
        return f"{c.get('nombre')} tiene opciones desde {_money(lo)} al mes: entra en lo que pueden invertir."
    return (f"{c.get('nombre')} empieza en {_money(lo)} al mes, más de lo que pueden invertir. En la guía van la "
            "opción pública, las becas y otros caminos compatibles para conversarlo.")


def favorite_career(state, ctx):
    fav = state.get("favorito")
    cid = fav["id"] if fav else (state["recommendations"][0]["id"] if state["recommendations"] else None)
    return _career(ctx, cid) if cid else {}


def _short_alternative(c, carreras):
    area = normalize(c.get("area") or "")
    dur = c.get("duracion_anios") or 99
    return next((x for x in carreras if x.get("id") != c.get("id") and area
                 and normalize(x.get("area") or "") == area and (x.get("duracion_anios") or 99) < dur), None)


def family_answers(c, carreras, budget=None):
    """Respuestas a las 3 preguntas que hace toda familia, SOLO con datos cargados."""
    salidas = (c.get("salidas_laborales") or [])[:5]
    trabajo = (f"Sus salidas laborales incluyen: {_join(salidas).lower()}." if salidas
               else "No tenemos salidas laborales cargadas para este camino.")
    if c.get("insercion_laboral_meses") is not None:
        trabajo += f" En promedio, el primer empleo llega en unos {_num(c['insercion_laboral_meses'])} meses."
    else:
        trabajo += (" No tenemos un dato confiable de cuánto tarda conseguir empleo; pueden revisarlo en el portal "
                    "estatal “Ponte en Carrera”.")
    lo, hi = c.get("pension_mensual_min_soles_ref"), c.get("pension_mensual_max_soles_ref")
    costo = f"Pensión mensual: {_cost_range(lo, hi)}."
    if budget is not None and lo is not None:
        costo += (f" Hay opciones desde {_money(lo)}, dentro de los {_money(budget)} que pueden pagar."
                  if lo <= budget else f" La pensión más baja ({_money(lo)}) supera los {_money(budget)} que pueden pagar.")
    if c.get("opcion_publica") == "Sí" or lo == 0:
        costo += " Existe opción pública."
    if c.get("becas"):
        costo += f" Becas: {c['becas']}."
    if c.get("costos_adicionales"):
        costo += f" Otros gastos: {c['costos_adicionales']}."
    dur = c.get("duracion_anios")
    duracion = f"{_num(dur)} años." if dur is not None else "Dato no disponible."
    alt = _short_alternative(c, carreras)
    if alt:
        duracion += (f" Si prefieren algo más corto, en la misma área está {alt.get('nombre')}"
                     + (f" ({_num(alt['duracion_anios'])} años)" if alt.get("duracion_anios") is not None else "") + ".")
    return {"trabajo": trabajo, "costo": costo, "duracion": duracion}


def family_summary(state, ctx):
    """Reporte familiar inteligente: quién soy, qué descubrimos, qué me preocupa, caminos con costos,
    duración y opciones públicas, y preguntas para conversar en casa. Solo datos cargados."""
    cfg = ctx["cfg"]
    nombre = state.get("name") or "el estudiante"
    fav = state.get("favorito") or {}
    c = favorite_career(state, ctx)
    fam = state.get("familia") or {}
    descubrimientos = disc.discoveries(state)
    momentos = disc.moments(state)
    p = state["profile"]
    lines = ["Guía para conversar en casa — PathFinder",
             f"Preparado por {nombre}. Es una guía para conversar, no un veredicto.", ""]

    lines.append("QUIÉN SOY")
    quien = [d["yo"] for d in descubrimientos if d["tipo"] in ("fortaleza", "aprendizaje", "interes")][:3]
    lines += [f"• {t}" for t in quien] or ["• Todavía me estoy conociendo."]
    lines.append("")

    if momentos or any(d["tipo"] == "valor" for d in descubrimientos):
        lines.append("QUÉ DESCUBRIMOS")
        for m in momentos:
            lines.append(f"• {m['titulo']}: aparecieron señales de {disc._join(m['senales'])}.")
        lines += [f"• {d['yo']}" for d in descubrimientos if d["tipo"] == "valor"]
        lines.append("")

    preocupa = [d["yo"] for d in descubrimientos if d["tipo"] == "preocupacion"]
    if preocupa:
        lines.append("QUÉ ME PREOCUPA")
        lines += [f"• {t}" for t in preocupa] + [""]

    if c:
        lines.append(f"EL CAMINO QUE {'ME ENTUSIASMA' if fav else 'MÁS ENCAJA CONMIGO'}: {c.get('nombre')} ({c.get('tipo')})")
        if fav.get("frase"):
            lines.append(f"Por qué me importa: “{fav['frase']}”")
        ev = engine.evidence(c, state["answers"])
        lines.append("¿Por qué es compatible? " + disc.why_text(c.get("nombre"), ev))
        ans = family_answers(c, ctx["carreras"], fam.get("presupuesto"))
        lines += [f"¿Da trabajo? {ans['trabajo']}", f"¿Cuánto cuesta? {ans['costo']}", f"¿Cuánto dura? {ans['duracion']}"]
        if c.get("requisitos"):
            lines.append("Requisitos: " + "; ".join(c["requisitos"]))
        lines.append("")
    others = [r for r in state["recommendations"] if r["id"] != c.get("id")]
    if others:
        lines.append("OTROS CAMINOS COMPATIBLES")
        for r in others:
            o = _career(ctx, r["id"])
            ev = engine.evidence(o, state["answers"], limit=1)
            dur = f"{_num(o['duracion_anios'])} años" if o.get("duracion_anios") is not None else "duración no disponible"
            publica = " · hay opción pública" if o.get("opcion_publica") == "Sí" or o.get("pension_mensual_min_soles_ref") == 0 else ""
            lines.append(f"• {o.get('nombre')} ({o.get('tipo')}) — {dur} · "
                         f"{_cost_range(o.get('pension_mensual_min_soles_ref'), o.get('pension_mensual_max_soles_ref'))}/mes"
                         + publica + (f" — por: {', '.join(ev[0]['senales'])}" if ev else ""))
        lines.append("")
    publicas = [_career(ctx, r["id"]).get("nombre") for r in state["recommendations"]
                if _career(ctx, r["id"]).get("opcion_publica") == "Sí"
                or _career(ctx, r["id"]).get("pension_mensual_min_soles_ref") == 0]
    lines.append("OPCIONES PÚBLICAS")
    lines.append(("Tienen opción pública: " + disc._join(publicas) + ".") if publicas
                 else "Ninguno de estos caminos tiene opción pública registrada en nuestros datos; vale la pena preguntar por becas.")
    lines.append("")
    if fam:
        lines.append("LO QUE CONVERSAMOS EN FAMILIA")
        if fam.get("preocupaciones"):
            lines.append("Les preocupa: " + ", ".join(fam["preocupaciones"]).lower() + ".")
        if fam.get("presupuesto") is not None:
            lines.append(f"Pueden invertir hasta {_money(fam['presupuesto'])} al mes.")
        lines.append("")
    rm = roadmap(state, ctx)
    lines += roadmap_text(rm) + [""]
    preguntas = list(cfg.get("preguntas_familia") or [])[:5]
    lines += ["PREGUNTAS PARA CONVERSAR EN CASA"] + [f"• {q}" for q in preguntas]
    lines += ["", cfg.get("disclaimer_familia") or ""]
    recs_data = []
    for r in state["recommendations"]:
        o = _career(ctx, r["id"])
        recs_data.append({"nombre": o.get("nombre"), "tipo": o.get("tipo"),
                          "duracion": f"{o.get('duracion_anios')} años" if o.get("duracion_anios") is not None else "—",
                          "costo": _cost_range(o.get("pension_mensual_min_soles_ref"), o.get("pension_mensual_max_soles_ref")),
                          "salidas": ", ".join((o.get("salidas_laborales") or [])[:5]) or "—",
                          "compatibilidad": r["compatibilidad"]})
    return {"type": "family_summary",
            "data": {"text": "\n".join(lines), "recomendaciones": recs_data, "preguntas": preguntas, "roadmap": rm,
                     "disclaimer": cfg.get("disclaimer_familia"), "nombre": state.get("name"),
                     "descubrimientos": descubrimientos,
                     "intereses": [area_label(a) for a in p["areas"]], "fortalezas": p["fortalezas"]}}


# ---------------------------------------------------------------- modo sobremesa (la familia participa)

FAMILY_WORRIES = [
    {"id": "trabajo", "label": "Que no consiga trabajo", "icono": "💼"},
    {"id": "costo", "label": "Que sea muy caro", "icono": "💰"},
    {"id": "duracion", "label": "Que demore muchos años", "icono": "⏱️"},
    {"id": "cambio", "label": "Que se arrepienta y cambie", "icono": "🔄"},
    {"id": "lejos", "label": "Que tenga que estudiar lejos", "icono": "📍"},
]
FAMILY_WHO = ["Mamá", "Papá", "Apoderado/a", "Otro familiar"]


def sobremesa_form(state, ctx):
    c = favorite_career(state, ctx)
    nombre = state.get("name") or "Tu hijo/a"
    return msg(f"📱 Pásale el celular a tu mamá, papá o apoderado.\n\n¡Hola! 👋 {nombre} está explorando "
               f"**{c.get('nombre', 'sus opciones')}**. Queremos escucharlos: marquen lo que más les preocupa "
               "y cuánto podrían invertir al mes. Toma 20 segundos.",
               payload={"type": "sobremesa_form",
                        "data": {"nombre": nombre, "carrera": c.get("nombre"), "quien": FAMILY_WHO,
                                 "preocupaciones": FAMILY_WORRIES, "presupuestos": [300, 600, 1000, 2000, None]}})


def sobremesa_result(state, ctx, value):
    value = value if isinstance(value, dict) else {}
    ids = [w for w in (value.get("preocupaciones") or []) if any(w == f["id"] for f in FAMILY_WORRIES)]
    budget = to_number(value.get("presupuesto"))
    quien = value.get("quien") if value.get("quien") in FAMILY_WHO else "La familia"
    c = favorite_career(state, ctx)
    if not c:
        return [msg("Primero necesito tus recomendaciones.", buttons=[btn("Ver mis caminos", "show_results")])]
    labels = {f["id"]: f for f in FAMILY_WORRIES}
    ans = family_answers(c, ctx["carreras"], budget)
    datos = []
    for w in ids:
        if w in ("trabajo", "costo", "duracion"):
            texto = ans[w]
        elif w == "cambio":
            ex = _profile_example(ctx["perfiles"], "miedo_error")
            texto = (f"Por eso el plan incluye explorar antes de decidir: conversar con alguien que estudió "
                     f"{c.get('nombre')} y visitar una institución. Dudar es parte del proceso." + (f" {ex}" if ex else ""))
        else:
            texto = ("Todavía no tenemos datos por ubicación (y preferimos no inventarlos). "
                     + ("Existe opción pública, que suele haber en más regiones. " if c.get("opcion_publica") == "Sí" else "")
                     + "Pregunten por institutos y universidades de su región que ofrezcan este camino.")
        datos.append({"tema": labels[w]["label"], "icono": labels[w]["icono"], "texto": texto})

    # ¿el camino favorito ya respeta lo que preocupa a la familia?
    lo = c.get("pension_mensual_min_soles_ref")
    fits_budget = budget is None or lo is None or lo <= budget
    fits_time = "duracion" not in ids or (c.get("duracion_anios") or 99) <= 3
    alternativa = None
    if not (fits_budget and fits_time):
        prof = copy.deepcopy(state["profile"])
        prof["presupuesto"] = budget
        prof["preocupacion_economica"] = prof.get("preocupacion_economica") or "costo" in ids
        prof["prefiere_corta"] = prof.get("prefiere_corta") or "duracion" in ids
        res = engine.generate_recommendations(prof, ctx["carreras"], ctx["cfg"])
        cands = [r for r in res.get("recommendations", []) if r["id"] != c.get("id") and r["dentro_presupuesto"]]
        same = [r for r in cands if normalize(r.get("area") or "") == normalize(c.get("area") or "")]
        pick = (same or cands or [None])[0]
        if pick:
            o = _career(ctx, pick["id"])
            ev = engine.evidence(o, state["answers"], limit=1)
            alternativa = {"id": pick["id"], "nombre": pick["nombre"], "tipo": pick.get("tipo"),
                           "duracion_anios": pick.get("duracion_anios"),
                           "costo": _cost_range(pick.get("pension_min"), pick.get("pension_max")),
                           "porque": ", ".join(ev[0]["senales"]) if ev else None,
                           "misma_area": bool(same)}
    state["familia"] = {"quien": quien, "preocupaciones": [labels[w]["label"] for w in ids], "presupuesto": budget}
    fav = state.get("favorito") or {}
    ev = engine.evidence(c, state["answers"])
    data = {
        "estudiante": {"nombre": state.get("name"), "carrera": c.get("nombre"), "frase": fav.get("frase"),
                       "evidencia": ev},
        "familia": {"quien": quien, "preocupaciones": [labels[w]["label"] for w in ids], "presupuesto": budget},
        "datos": datos, "cumple": fits_budget and fits_time, "alternativa": alternativa,
    }
    intro = (f"Así se ve la conversación entre {state.get('name') or 'el estudiante'} y {quien.lower()} 💬. "
             "Los datos vienen solo de nuestra base de carreras.")
    return [msg(intro, payload={"type": "sobremesa", "data": data},
                buttons=[btn("📄 Guardar como guía familiar", "share"), btn("Volver a mis caminos", "show_results")])]


def family_options(state, prefix=None):
    return [msg((prefix + "\n\n" if prefix else "") + "Ahora, conversemos en casa 👨‍👩‍👧. "
                "¿Cómo prefieres hacerlo?",
                buttons=[btn("📱 Modo sobremesa: pásale el celular", "sobremesa"),
                         btn("📄 Guía para mi familia", "share"), btn("Volver a mis caminos", "show_results")])]

# ---------------------------------------------------------------- entrevista adaptativa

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
                word = (last.get("palabras") or [area_label(a).lower()])[0]
                out.append({"id": f"deepen:{a}", "text": f"Me contaste de «{word}». {DEEPEN[a]}",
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
    """Elige la siguiente pregunta (la IA puede elegir entre candidatas y reformularla) y la hace."""
    state["phase"] = "explore"
    cands = candidates(state, last)
    if not cands:
        return _go_discover(state, ctx, prefix=prefix)
    pick = llm.next_question(ctx["cfg"], last.get("text"), cands) if last else None
    chosen = next((c for c in cands if pick and c["id"] == pick["id"]), cands[0])
    text = pick["text"] if pick else chosen["text"]
    if chosen["id"].startswith("deepen:"):
        state["deepened"].append(chosen["id"].split(":", 1)[1])
    else:
        state["asked"].append(chosen["id"])
    state["current_q"] = {"id": chosen["id"], "text": text}
    state["retries"] = 0
    buttons = [btn("Ya, muéstrame lo que descubriste ✨", "finish_explore")] \
        if state.get("turn", 0) >= MIN_TURNS - 1 and state["profile"]["areas"] else None
    chips = AREA_EXAMPLES[:6] if not state["profile"]["areas"] and state.get("turn", 0) == 0 else None
    out = [msg(prefix)] if prefix else []
    m = msg(text, buttons=buttons, chips=chips)
    if pick:
        m["ia_pregunta"] = True
    out.append(m)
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
    out.append(msg(f"Esto vi en ti{', ' + state['name'] if state.get('name') else ''}. "
                   "Antes de hablar de carreras: ¿te reconoces?",
                   payload=data,
                   buttons=[btn("Sí, ese soy yo", "confirm_profile"),
                            btn("Quiero contarte algo más", "add_more")]))
    return out


# ---------------------------------------------------------------- preguntas por fase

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
            "¡Hola! Soy PathFinder 🧭. No vamos a hacer un test: vamos a conversar sobre cosas que has vivido "
            "y te contaré lo que veo en ti. Después, caminos donde eso encaja. Unos 10 minutos.")
        out.append(msg(text, buttons=[btn("Empezar a conversar", "start")]))
    elif phase == "ask_name":
        out.append(msg("Para empezar, ¿cómo te llamas?"))
    elif phase == "ask_age":
        out.append(msg(f"¡Mucho gusto, {state['name']}! ¿Cuántos años tienes?"))
    elif phase == "edit":
        out.append(msg("Claro. Toca «No me representa» en lo que no encaje, o cuéntame algo más de ti.",
                       buttons=[btn("Contarte algo más", "add_more"), btn("Volver a lo que descubrimos", "show_discovery")]))
    elif phase == "add_more":
        out.append(msg("Cuéntame algo más de ti que creas que no vimos: algo que disfrutes, que te salga bien o "
                       "que te importe.", chips=AREA_EXAMPLES[4:]))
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
        out.append(msg(f"Y tu siguiente paso, para que esto no se quede en ideas: **{rm['hoy'][0]}**"
                       if rm.get("hoy") else "Y para que esto no se quede en ideas, tus próximos pasos:",
                       payload={"type": "roadmap", "data": rm},
                       buttons=[btn("Volver a mis caminos", "show_results"), btn("Empezar de nuevo", "restart")]))
    return out


def run_recommendations(state, ctx):
    """Etapa 5: caminos compatibles. El motor determinista decide; la IA solo redacta el «¿por qué?»."""
    result = engine.generate_recommendations(state["profile"], ctx["carreras"], ctx["cfg"])
    if result["status"] == "sin_datos":
        state["phase"] = "no_data"
        return [msg("Todavía no se han cargado las carreras en el sistema 🙈. El equipo debe completarlas en el "
                    "panel de administración. Vuelve a intentarlo en un momento.",
                    buttons=[btn("Reintentar", "show_results")])]
    if result["status"] == "info_insuficiente":
        state["phase"] = "add_more"
        return [msg("Aún no te conozco lo suficiente para mostrarte caminos (y no quiero darte opciones "
                    "genéricas). ¿Me cuentas al menos una actividad que disfrutes? Por ejemplo:",
                    chips=AREA_EXAMPLES)]
    recs = result["recommendations"]
    for r in recs:
        c = _career(ctx, r["id"])
        r["tarjeta_familia"] = family_card(c, ctx["carreras"])
        r["evidencia"] = engine.evidence(c, state["answers"])
        r["senales"] = len({s for e in r["evidencia"] for s in e["senales"]})
        r["porque"] = disc.why_text(r["nombre"], r["evidencia"])
        r["favorito"] = bool(state.get("favorito") and state["favorito"]["id"] == r["id"])
    ia = llm.explain_paths(ctx["cfg"], [{"id": r["id"], "nombre": r["nombre"],
                                         "frases": [e["frase"] for e in r["evidencia"]],
                                         "senales": list(dict.fromkeys(s for e in r["evidencia"] for s in e["senales"]))}
                                        for r in recs if r["evidencia"]])
    for r in recs:
        if r["id"] in ia:
            r["porque"], r["porque_ia"] = ia[r["id"]], True
    state["recommendations"] = [{"id": r["id"], "nombre": r["nombre"], "compatibilidad": r["compatibilidad"],
                                 "score": r["score"], "tipo": r["tipo"], "duracion_anios": r["duracion_anios"],
                                 "pension_min": r["pension_min"], "pension_max": r["pension_max"]} for r in recs]
    intro = "Caminos donde lo que eres encaja. No son una decisión: son opciones para explorar."
    if result["filtro_presupuesto"] is not None or result["filtro_economico"]:
        intro += " Primero van los que se ajustan a tu presupuesto."
    if result["fuera_de_presupuesto"]:
        intro += " Alguno lo supera: revisa si tiene opción pública o becas."
    return [msg(intro, payload={"type": "recommendations", "data": recs},
                buttons=[btn("Comparar caminos", "compare"),
                         btn("👨‍👩‍👧 Conversar en casa", "family_prep")])]


# ---------------------------------------------------------------- manejo de turnos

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

    if text and state["phase"] not in ("ask_name", "ask_age"):
        out += concern_messages(state, detect_concerns(text), ctx, text)

    if action:
        out += _handle_action(state, action, value, ctx)
    elif text:
        out += _handle_text(state, text, ctx, had_concern=bool(out))
    return _resp(state, out, ctx)


def live_signals(state):
    """«Lo que voy descubriendo de ti»: señales reales (no carreras ni porcentajes) durante la conversación."""
    if PHASE_STEP.get(state["phase"], 1) not in (2, 3):
        return None
    senales = []
    for ans in state["answers"].values():
        senales += disc.moment_signals(ans) + list(ans.get("palabras") or [])
    senales = list(dict.fromkeys(senales))
    return senales or None


def _resp(state, messages, ctx=None):
    return {"state": state, "messages": messages, "progress": progress(state), "senales": live_signals(state)}


def _handle_action(state, action, value, ctx):
    if action == "start":
        return ask(state, "ask_name", ctx)
    if action == "age_continue":
        return ask(state, "explore", ctx, prefix="¡Genial, sigamos! Igual puede servirte como referencia.")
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
        return [msg("Esto ganas y esto sacrificas con cada camino. ¿Qué te pesa más al decidir?",
                    payload={"type": "comparison", "data": _comparison_data(state, ctx)})]
    if action == "priorities":
        state["priorities"] = value or {}
        fit = engine.best_fit(state["recommendations"], state["priorities"])
        data = _comparison_data(state, ctx)
        data["ajuste"] = fit
        if not fit["mejor"]:
            return [msg("Primero necesito tus caminos compatibles.")]
        return [msg(f"Según tus prioridades ({fit['motivo']}), el camino mejor ajustado es "
                    f"**{fit['mejor']['nombre']}**. Es un dato para pensar, no una decisión: puedes mover tus "
                    "prioridades cuando quieras.",
                    payload={"type": "comparison", "data": data},
                    buttons=[btn(f"⭐ Me quedo con {fit['mejor']['nombre']}", "favorite", fit["mejor"]["id"]),
                             btn("👨‍👩‍👧 Conversar en casa", "family_prep")])]
    if action == "share":
        # la pregunta de dinero vive en el acto familiar (no corta el momento de «¿te reconoces?»)
        if not state.get("budget_asked") and not state.get("familia") and state["profile"]["presupuesto"] is None \
                and state["recommendations"]:
            return ask(state, "ask_budget", ctx)
        return ask(state, "share", ctx)
    if action == "favorite":
        c = _career(ctx, value)
        if not c:
            return [msg("No encontré ese camino.")]
        state["favorito"] = {"id": c["id"], "nombre": c.get("nombre"), "frase": None}
        state["phase"] = "why_fav"
        return [msg(f"⭐ ¡Buena elección! En una frase: ¿por qué **{c.get('nombre')}** te importa? "
                    "Es lo que más ayuda a que tu familia te entienda.",
                    buttons=[btn("Prefiero no escribirlo", "fav_skip")])]
    if action == "fav_skip":
        state["phase"] = "share"
        return family_options(state)
    if action == "family_prep":
        if not state["recommendations"]:
            return [msg("Primero necesito tus caminos compatibles.")]
        if not state.get("favorito"):
            return [msg("¿Cuál de tus caminos te entusiasma más? Con ese preparamos la conversación.",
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


def _comparison_data(state, ctx):
    cols = []
    for r in state["recommendations"]:
        c = _career(ctx, r["id"])
        cols.append({"id": r["id"], "nombre": c.get("nombre"), "tipo": c.get("tipo"),
                     "duracion_anios": c.get("duracion_anios"),
                     "costo": _cost_range(c.get("pension_mensual_min_soles_ref"), c.get("pension_mensual_max_soles_ref")),
                     "pension_min": c.get("pension_mensual_min_soles_ref"),
                     "compatibilidad": r["compatibilidad"], "score": r["score"],
                     "opcion_publica": c.get("opcion_publica"),
                     "salidas": (c.get("salidas_laborales") or [])[:3]})
    return {"columnas": cols, "prioridades": state.get("priorities")}


def _details(state, cid, ctx):
    """Datos verificables + Reality Check + Career GPS de un camino."""
    c = _career(ctx, cid)
    if not c:
        return [msg("No encontré ese camino en los datos.")]
    if cid not in state["viewed"]:
        state["viewed"].append(cid)
    payload = details_payload(c, ctx["carreras"])
    fav = state.get("favorito") and state["favorito"]["id"] == cid
    out = [msg(f"Así sería tu vida en {c.get('nombre')}:", payload=payload,
               buttons=[btn("Volver a mis caminos", "show_results")] if fav else
               [btn("⭐ Este me entusiasma", "favorite", cid), btn("Volver a mis caminos", "show_results")])]
    if len(state["viewed"]) >= 2 and not state["compare_offered"]:
        state["compare_offered"] = True
        out.append(msg("Ya revisaste más de un camino. ¿Quieres compararlos lado a lado?",
                       buttons=[btn("Sí, comparar", "compare"), btn("Ahora no", "show_results")]))
    return out


def _handle_text(state, text, ctx, had_concern=False):
    phase = state["phase"]
    cfg = ctx["cfg"]

    if phase == "welcome":
        return ask(state, "ask_name", ctx)

    if phase == "ask_name":
        name = re.sub(r"^(hola[,!.\s]*)?(me llamo|mi nombre es|soy)\s+", "", text, flags=re.I).strip(" .!")
        name = name.split()[0] if name else ""
        if len(name) < 2 or len(name) > 30 or not re.match(r"^[A-Za-zÁÉÍÓÚÑáéíóúñü'-]+$", name):
            return [msg("¿Me dices tu nombre? Debe tener al menos 2 letras 🙂")]
        state["name"] = name.capitalize()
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
        return ask(state, "explore", ctx, prefix="¡Genial! No hay respuestas correctas: cuéntame como si "
                                                 "conversáramos.")

    if phase in ("explore", "add_more"):
        used_ai = []
        return _tag_ai(_explore_turn(state, text, ctx, had_concern, used_ai), bool(used_ai))

    if phase in ("discover", "edit"):
        t = normalize(text)
        if t.startswith(("si", "ok", "de acuerdo", "esta bien", "correcto", "claro", "ya", "dale", "listo")):
            return _handle_action(state, "confirm_profile", None, ctx)
        if t.startswith("no") or "cambiar" in t:
            return ask(state, "edit", ctx)
        ans = analyze_answer(text, "comentario", cfg)
        used_ai = ans.pop("_ia", False)
        if not any(ans[k] for k in ("areas", "keywords", "fortalezas", "valores", "aprendizaje")) and not had_concern:
            return [msg("¿Te reconoces en lo que vi? Puedes tocar «Sí, ese soy yo», marcar «No me representa» "
                        "en lo que no encaje o contarme algo más de ti.")]
        state["answers"][f"extra{len(state['answers'])}"] = ans
        recompute_profile(state)
        return _tag_ai(_go_discover(state, ctx, prefix="Lo sumé a lo que sé de ti."), used_ai)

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


def _tag_ai(messages, used_ai):
    """Marca el último mensaje con texto para que el chat muestre «Gemini analizó tu respuesta»."""
    if used_ai:
        for m in reversed(messages):
            if m.get("text"):
                m["ia_analisis"] = True
                break
    return messages


def _explore_turn(state, text, ctx, had_concern, used_ai):
    """Un turno de la entrevista: escuchar → interpretar → decidir si profundizar, preguntar otra cosa o
    mostrar lo descubierto."""
    phase = state["phase"]
    t = normalize(text)
    if (phase == "explore" and state.get("turn", 0) >= 3 and len(t) < 40
            and contains_any(" " + t + " ", FINISH_WORDS)):
        return _go_discover(state, ctx, prefix="¡Gracias por contarme todo esto!")
    q = state.get("current_q") or {}
    ans = analyze_answer(text, q.get("text") or "Cuéntame algo de ti", ctx["cfg"])
    if ans.pop("_ia", False):
        used_ai.append(True)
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
    careers = [_career(ctx, r["id"]) for r in state["recommendations"]]
    answer = llm.answer_question(ctx["cfg"], text, careers)
    if answer:
        m = msg(answer)
        m["ia"] = True  # el frontend muestra la etiqueta «Respondido con Gemini»
        return [m]
    if any(w in t for w in ("que significa", "que es", "no entiendo")):
        return [msg("¡Buena pregunta! Dime qué palabra no entendiste y te la explico con un ejemplo. Por ejemplo: "
                    "“pensión” es lo que se paga cada mes, como una mensualidad del celular pero para estudiar.")]
    return [msg("Puedo contarte más de cualquiera de tus caminos, compararlos o preparar un resumen para tu familia.",
                buttons=[btn(f"Detalles de {r['nombre']}", "details", r["id"]) for r in state["recommendations"][:3]]
                + [btn("Comparar", "compare")])]
