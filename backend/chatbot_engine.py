"""Motor conversacional (máquina de estados, Req 1, 2, 3.3-3.4, 4.3-4.5, 5, 6, 7, 8, 9.3).

El servidor es *stateless*: el navegador envía el estado completo en cada turno y
lo guarda en localStorage. Así no se almacenan datos personales en el servidor.
"""
import copy
import re

import llm
import recommendation_engine as engine
from schema import CURSOS
from taxonomy import (AREA_EXAMPLES, COMPETENCE_EXAMPLES, SUBJECT_EXAMPLES, area_label,
                      detect_areas, detect_courses, detect_strengths, is_dont_know)
from textutil import contains_any, normalize, to_number

STEPS = ["Conociéndote", "Explorando intereses", "Tu perfil", "Tus caminos", "Compartir"]
PHASE_STEP = {
    "welcome": 1, "ask_name": 1, "ask_age": 1, "age_out": 1,
    "q1": 2, "q1_follow": 2, "q2": 2, "q3": 2, "add_more": 2,
    "summary": 3, "edit": 3, "ask_budget": 3,
    "results": 4, "no_data": 4,
    "share": 5, "why_fav": 5, "sobremesa": 5,
}
BACK = {"ask_age": "ask_name", "age_out": "ask_age", "q1": "ask_age", "q1_follow": "q1", "q2": "q1",
        "q3": "q2", "add_more": "summary", "summary": "q3", "edit": "summary", "ask_budget": "summary",
        "results": "ask_budget", "no_data": "ask_budget", "share": "results", "why_fav": "results",
        "sobremesa": "results"}

QUESTIONS = {
    "q1": "Cuéntame, ¿qué actividades disfrutas en tu tiempo libre? Puedes escribir con tus palabras 🙂",
    "q2": "¿Qué cursos del colegio te gustan más o se te hacen más fáciles?",
    "q3": "Piensa en un momento en que te sentiste bueno/a haciendo algo. ¿Qué estabas haciendo?",
}

REFLECTIVE = [
    "¿Te imaginas trabajando en esto dentro de 5 años?",
    "¿Qué parte de este camino te emociona más y cuál te da dudas?",
    "Si un amigo te contara que va a estudiar esto, ¿qué le preguntarías?",
]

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
        "version": 1, "phase": "welcome", "name": None, "age": None, "answers": {},
        "profile": {"areas": [], "keywords": [], "fortalezas": [], "cursos": [], "presupuesto": None,
                    "preocupacion_economica": False, "prefiere_corta": False, "preocupaciones": []},
        "recommendations": [], "viewed": [], "priorities": None, "compare_offered": False,
        "retries": 0, "follow_kw": None, "favorito": None, "familia": None,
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

def recompute_profile(state):
    areas, kws, strengths, cursos, palabras = [], [], [], [], []
    for ans in state["answers"].values():
        areas += ans.get("areas", [])
        kws += ans.get("keywords", [])
        strengths += ans.get("fortalezas", [])
        cursos += ans.get("cursos", [])
        palabras += ans.get("palabras", [])
    p = state["profile"]
    p["areas"] = list(dict.fromkeys(areas))
    p["keywords"] = list(dict.fromkeys(kws))
    p["fortalezas"] = list(dict.fromkeys(strengths))
    p["cursos"] = list(dict.fromkeys(cursos))
    p["palabras"] = list(dict.fromkeys(palabras))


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
    ai = llm.extract_profile(cfg, text, question)
    if ai:
        areas = list(dict.fromkeys(areas + ai["areas"]))
        kws = list(dict.fromkeys(kws + ai["keywords"]))
        strengths = list(dict.fromkeys(strengths + ai["fortalezas"]))
    palabras = list(dict.fromkeys(display_word(text, k) for k in kws))
    return {"text": text, "areas": areas, "keywords": kws, "palabras": palabras, "fortalezas": strengths,
            "cursos": cursos, "_ia": bool(ai)}


def _signals(ans):
    """Lo que entendimos de una respuesta, en palabras simples."""
    s = list(ans.get("palabras") or [])
    s += [area_label(a).lower() for a in ans.get("areas", [])]
    s += list(ans.get("fortalezas") or [])
    s += list(ans.get("cursos") or [])
    return list(dict.fromkeys(s))[:4]


def mirror_lines(state):
    """El espejo: «cuando dijiste X, entendí Y» (en vez de una etiqueta)."""
    lines = []
    for ans in state["answers"].values():
        text = (ans.get("text") or "").strip()
        sig = _signals(ans)
        if text and sig:
            frase = text if len(text) <= 70 else text[:67].rstrip() + "…"
            lines.append(f"• Cuando dijiste “{frase}”, entendí: {', '.join(sig)}")
    return lines


def profile_summary_text(state):
    mirror = mirror_lines(state)
    if mirror:
        return "\n".join([f"Esto es lo que entendí de ti, {state['name'] or ''}:".replace(" ,", ","), *mirror,
                          "", "¿Te reconoces en esto? Si algo no te representa, lo cambiamos."])
    p = state["profile"]
    areas = ", ".join(area_label(a) for a in p["areas"]) or "todavía no lo tengo claro"
    kws = ", ".join((p.get("palabras") or p["keywords"])[:6])
    fort = ", ".join(p["fortalezas"]) or "las iremos descubriendo"
    lines = [f"Esto es lo que entendí de ti, {state['name'] or ''}:".replace(" ,", ","),
             f"• Te interesa: {areas}" + (f" ({kws})" if kws else "")]
    if p.get("cursos"):
        lines.append("• Cursos que te gustan: " + ", ".join(p["cursos"]))
    lines += [f"• Tus fortalezas: {fort}", "¿Estás de acuerdo?"]
    return "\n".join(lines)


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
    lines = ["Próximos pasos:"]
    for label, key in (("HOY", "hoy"), ("ESTA SEMANA", "semana"), ("ESTE MES", "mes")):
        if rm[key]:
            lines.append(f"{label}:")
            lines += [f"  → {t}" for t in rm[key]]
    if rm.get("tip"):
        lines.append(f"Tip: {rm['tip']}")
    return lines


def details_payload(c):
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
        },
    }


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
    """Guía para conversar en familia (no un informe): sus palabras, su camino, respuestas con datos."""
    cfg = ctx["cfg"]
    nombre = state.get("name") or "el estudiante"
    fav = state.get("favorito") or {}
    c = favorite_career(state, ctx)
    fam = state.get("familia") or {}
    lines = [f"Guía para conversar en familia — Camino Real",
             f"Preparada con {nombre}. Es una guía para conversar, no un veredicto.", ""]
    mirror = mirror_lines(state)
    if mirror:
        lines += [f"LO QUE {nombre.upper()} NOS CONTÓ"] + mirror + [""]
    rec = next((r for r in state["recommendations"] if r["id"] == c.get("id")), None)
    if c:
        lines.append(f"EL CAMINO QUE {'LE ENTUSIASMA' if fav else 'MÁS ENCAJA'}: {c.get('nombre')} ({c.get('tipo')})")
        if fav.get("frase"):
            lines.append(f"Por qué le importa, en sus palabras: “{fav['frase']}”")
        ev = engine.evidence(c, state["answers"])
        if ev:
            lines.append("Por qué encaja: " + "; ".join(f"dijo “{e['frase']}” ({', '.join(e['senales'])})" for e in ev))
        ans = family_answers(c, ctx["carreras"], fam.get("presupuesto"))
        lines += [f"¿Da trabajo? {ans['trabajo']}", f"¿Cuánto cuesta? {ans['costo']}", f"¿Cuánto dura? {ans['duracion']}"]
        if c.get("requisitos"):
            lines.append("Requisitos: " + "; ".join(c["requisitos"]))
        lines.append("")
    others = [r for r in state["recommendations"] if r["id"] != c.get("id")]
    if others:
        lines.append("OTROS CAMINOS QUE TAMBIÉN ENCAJAN")
        for r in others:
            o = _career(ctx, r["id"])
            ev = engine.evidence(o, state["answers"], limit=1)
            dur = f"{_num(o['duracion_anios'])} años" if o.get("duracion_anios") is not None else "duración no disponible"
            lines.append(f"• {o.get('nombre')} ({o.get('tipo')}) — {dur} · "
                         f"{_cost_range(o.get('pension_mensual_min_soles_ref'), o.get('pension_mensual_max_soles_ref'))}/mes"
                         + (f" — por: {', '.join(ev[0]['senales'])}" if ev else ""))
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
    lines += ["PREGUNTAS PARA HACERSE JUNTOS"] + [f"• {q}" for q in preguntas]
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
                     "intereses": [area_label(a) for a in state["profile"]["areas"]],
                     "fortalezas": state["profile"]["fortalezas"]}}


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
    return [msg((prefix + "\n\n" if prefix else "") + "Ahora preparemos la conversación con tu familia 👨‍👩‍👧. "
                "¿Cómo prefieres hacerlo?",
                buttons=[btn("📱 Modo sobremesa: pásale el celular", "sobremesa"),
                         btn("📄 Guía para mi familia", "share"), btn("Volver a mis caminos", "show_results")])]

# ---------------------------------------------------------------- preguntas por fase

def ask(state, phase, ctx, prefix=None):
    state["phase"] = phase
    cfg = ctx["cfg"]
    out = [msg(prefix)] if prefix else []
    if phase == "welcome":
        text = cfg.get("texto_bienvenida") or (
            "¡Hola! Soy Camino Real 🧭. Te voy a acompañar a descubrir caminos de estudio que vayan contigo. "
            "No es un examen: no hay respuestas correctas ni incorrectas. Te haré unas preguntas sobre lo que "
            "te gusta y lo que se te da bien, y al final te mostraré al menos 3 opciones de carreras o programas "
            "técnicos con datos reales. Toma unos 10 minutos.")
        out.append(msg(text, buttons=[btn("¡Comencemos!", "start")]))
    elif phase == "ask_name":
        out.append(msg("Para empezar, ¿cómo te llamas?"))
    elif phase == "ask_age":
        out.append(msg(f"¡Mucho gusto, {state['name']}! ¿Cuántos años tienes?"))
    elif phase == "q1":
        state["retries"] = 0
        out.append(msg(QUESTIONS["q1"], chips=AREA_EXAMPLES[:6]))
    elif phase == "q2":
        out.append(msg(QUESTIONS["q2"], chips=SUBJECT_EXAMPLES))
    elif phase == "q3":
        out.append(msg(QUESTIONS["q3"], chips=COMPETENCE_EXAMPLES))
    elif phase == "summary":
        out.append(msg(profile_summary_text(state),
                       buttons=[btn("Sí, así soy", "confirm_profile"), btn("Quiero cambiar algo", "edit_profile")]))
    elif phase == "edit":
        out.append(msg("Claro, ¿qué quieres cambiar?",
                       buttons=[btn("Mis actividades favoritas", "redo", "q1"), btn("Mis cursos favoritos", "redo", "q2"),
                                btn("En qué soy bueno/a", "redo", "q3"), btn("Agregar algo más", "redo", "add_more")]))
    elif phase == "add_more":
        out.append(msg("Cuéntame algo más que te guste hacer o que te salga bien.", chips=AREA_EXAMPLES[4:]))
    elif phase == "ask_budget":
        out.append(msg("Una última pregunta (opcional): ¿cuánto podría invertir tu familia al mes en tus estudios? "
                       "Me sirve para priorizar opciones realistas.",
                       buttons=[btn("Hasta S/ 500", "budget", 500), btn("Hasta S/ 1000", "budget", 1000),
                                btn("Hasta S/ 2000", "budget", 2000), btn("Prefiero no decir", "budget", None)]))
    elif phase == "results":
        out += run_recommendations(state, ctx)
    elif phase == "share":
        out.append(msg("¡Listo! Aquí tienes un resumen para compartir con tu familia. Puedes copiarlo o imprimirlo.",
                       payload=family_summary(state, ctx),
                       buttons=[btn("Volver a mis caminos", "show_results"), btn("Empezar de nuevo", "restart")]))
    return out


def run_recommendations(state, ctx):
    result = engine.generate_recommendations(state["profile"], ctx["carreras"], ctx["cfg"])
    if result["status"] == "sin_datos":
        state["phase"] = "no_data"
        return [msg("Todavía no se han cargado las carreras en el sistema 🙈. El equipo debe completarlas en el "
                    "panel de administración. Vuelve a intentarlo en un momento.",
                    buttons=[btn("Reintentar", "show_results")])]
    if result["status"] == "info_insuficiente":
        state["phase"] = "add_more"
        return [msg("Aún no te conozco lo suficiente para darte buenas recomendaciones (y no quiero darte opciones "
                    "genéricas). ¿Me cuentas al menos una actividad que disfrutes? Por ejemplo:",
                    chips=AREA_EXAMPLES)]
    recs = result["recommendations"]
    for r in recs:
        c = _career(ctx, r["id"])
        r["tarjeta_familia"] = family_card(c, ctx["carreras"])
        r["evidencia"] = engine.evidence(c, state["answers"])
        r["senales"] = len({s for e in r["evidencia"] for s in e["senales"]})
        r["favorito"] = bool(state.get("favorito") and state["favorito"]["id"] == r["id"])
    state["recommendations"] = [{"id": r["id"], "nombre": r["nombre"], "compatibilidad": r["compatibilidad"],
                                 "score": r["score"], "tipo": r["tipo"], "duracion_anios": r["duracion_anios"],
                                 "pension_min": r["pension_min"], "pension_max": r["pension_max"]} for r in recs]
    intro = "Encontré estos caminos para ti:"
    if result["filtro_presupuesto"] is not None or result["filtro_economico"]:
        intro = "Encontré estos caminos para ti, priorizando opciones que se ajustan a tu presupuesto:"
    out = [msg(intro, payload={"type": "recommendations", "data": recs})]
    if result["fuera_de_presupuesto"]:
        out.append(msg("Nota: algunas opciones superan el presupuesto indicado; las incluyo porque encajan contigo. "
                       "Revisa si tienen opción pública o becas."))
    out.append(msg("Cada camino muestra **por qué** te lo recomiendo, con tus propias palabras. Toca “Ver detalles” "
                   "para requisitos, costos y salidas laborales, o ⭐ en el que más te entusiasme para preparar la "
                   "conversación con tu familia.",
                   buttons=[btn("Comparar opciones", "compare"),
                            btn("👨‍👩‍👧 Preparar conversación familiar", "family_prep")]))
    out.append(msg("Y para que esto no se quede en ideas, aquí van tus próximos pasos 🚀",
                   payload={"type": "roadmap", "data": roadmap(state, ctx)}))
    return out


# ---------------------------------------------------------------- manejo de turnos

def handle(state, message=None, action=None, value=None, ctx=None):
    state = copy.deepcopy(state) if state else new_state()
    out = []
    text = (message or "").strip()

    if action in ("init", "restart"):
        state = new_state()
        return _resp(state, ask(state, "welcome", ctx), ctx)
    if action == "back" or (text and normalize(text) in ("atras", "volver", "regresar")):
        prev = BACK.get(state["phase"], state["phase"])
        return _resp(state, ask(state, prev, ctx, prefix="Volvamos un paso."), ctx)
    if text and contains_any(normalize(text), COMPAT_QUESTION):
        live = live_compat(state, ctx)
        if not live:
            return _resp(state, [msg("Todavía no te conozco lo suficiente. Cuéntame qué te gusta y verás tu "
                                     "compatibilidad subir 🎯")], ctx)
        return _resp(state, [msg("Así vas ahora mismo 👇 Mientras más me cuentes, más afino.",
                                 payload={"type": "compat", "data": live})], ctx)

    if text and state["phase"] not in ("ask_name", "ask_age"):
        out += concern_messages(state, detect_concerns(text), ctx, text)

    if action:
        out += _handle_action(state, action, value, ctx)
    elif text:
        out += _handle_text(state, text, ctx, had_concern=bool(out))
    return _resp(state, out, ctx)


COMPAT_QUESTION = ["que tanto me adapta", "que tan compatible", "cuanto encajo", "que tanto encajo",
                   "mi compatibilidad", "como voy", "que tan bien encajo"]


def live_compat(state, ctx):
    """Barra en tiempo real (spec-req Req 3): solo con algo de perfil y entre los pasos 2 y 4."""
    if not ctx or PHASE_STEP.get(state["phase"], 1) not in (2, 3, 4):
        return None
    p = state["profile"]
    if not (p["areas"] or p["keywords"] or p["fortalezas"] or p["cursos"]):
        return None
    live = engine.live_compatibility(p, ctx["carreras"], ctx["cfg"])
    if not live:
        return None
    # Señales reales (lo que el estudiante dijo), no un porcentaje: la barra crece con cada señal nueva.
    senales = []
    for ans in state["answers"].values():
        senales += _signals(ans)
    live["senales"] = list(dict.fromkeys(senales))
    return live


def _resp(state, messages, ctx=None):
    return {"state": state, "messages": messages, "progress": progress(state), "compat": live_compat(state, ctx)}


def _handle_action(state, action, value, ctx):
    cfg = ctx["cfg"]
    if action == "start":
        return ask(state, "ask_name", ctx)
    if action == "age_continue":
        return ask(state, "q1", ctx, prefix="¡Genial, sigamos! Igual puede servirte como referencia.")
    if action == "general_tips":
        return [msg("Algunas ideas generales: 1) anota qué actividades disfrutas, 2) conversa con personas que "
                    "trabajan en lo que te interesa, 3) visita ferias vocacionales, 4) habla con el orientador "
                    "de tu colegio.", buttons=[btn("Continuar de todos modos", "age_continue")])]
    if action == "confirm_profile":
        return ask(state, "ask_budget", ctx, prefix="¡Perfecto! 💪")
    if action == "edit_profile":
        return ask(state, "edit", ctx)
    if action == "redo":
        if value in ("q1", "q2", "q3"):
            state["answers"].pop(value, None)
            if value == "q1":
                state["answers"].pop("q1_follow", None)
            recompute_profile(state)
            state["redo"] = True
            return ask(state, value, ctx)
        return ask(state, "add_more", ctx)
    if action == "budget":
        state["profile"]["presupuesto"] = to_number(value) if value is not None else None
        return [msg("Estoy buscando las mejores opciones para ti… 🔎")] + ask(state, "results", ctx)
    if action in ("show_results", "recalc"):
        prefix = "Recalculé tus caminos con lo que me contaste." if action == "recalc" else None
        return ask(state, "results", ctx, prefix=prefix)
    if action == "details":
        return _details(state, value, ctx)
    if action == "compare":
        state["phase"] = "results"
        return [msg("Aquí puedes comparar tus opciones lado a lado. Usa “Mis prioridades” para decirme qué te "
                    "importa más y te diré cuál se ajusta mejor.",
                    payload={"type": "comparison", "data": _comparison_data(state, ctx)})]
    if action == "priorities":
        state["priorities"] = value or {}
        fit = engine.best_fit(state["recommendations"], state["priorities"])
        data = _comparison_data(state, ctx)
        data["ajuste"] = fit
        if not fit["mejor"]:
            return [msg("Primero necesito tus recomendaciones.")]
        return [msg(f"Según tus prioridades ({fit['motivo']}), el camino mejor ajustado es "
                    f"**{fit['mejor']['nombre']}**. Puedes mover tus prioridades cuando quieras y lo recalculo.",
                    payload={"type": "comparison", "data": data},
                    buttons=[btn("Compartir con mi familia", "share")])]
    if action == "share":
        return ask(state, "share", ctx)
    if action == "favorite":
        c = _career(ctx, value)
        if not c:
            return [msg("No encontré ese camino.")]
        state["favorito"] = {"id": c["id"], "nombre": c.get("nombre"), "frase": None}
        state["phase"] = "why_fav"
        return [msg(f"⭐ ¡Buena elección! En una frase: ¿por qué **{c.get('nombre')}** te importa? "
                    "Es lo que más convence a una familia.",
                    buttons=[btn("Prefiero no escribirlo", "fav_skip")])]
    if action == "fav_skip":
        state["phase"] = "share"
        return family_options(state)
    if action == "family_prep":
        if not state["recommendations"]:
            return [msg("Primero necesito tus recomendaciones.")]
        if not state.get("favorito"):
            return [msg("¿Cuál de tus caminos te entusiasma más? Con ese preparamos la conversación.",
                        buttons=[btn(f"⭐ {r['nombre']}", "favorite", r["id"]) for r in state["recommendations"]])]
        state["phase"] = "share"
        return family_options(state)
    if action == "sobremesa":
        if not state["recommendations"]:
            return [msg("Primero necesito tus recomendaciones.")]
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
    c = _career(ctx, cid)
    if not c:
        return [msg("No encontré ese camino en los datos.")]
    if cid not in state["viewed"]:
        state["viewed"].append(cid)
    out = [msg(f"Esto es lo que necesitas saber sobre {c.get('nombre')}:", payload=details_payload(c))]
    out.append(msg(REFLECTIVE[(len(state["viewed"]) - 1) % len(REFLECTIVE)]))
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
            return [msg(f"Camino Real está diseñado para estudiantes de {lo} a {hi} años, pero igual puedo darte "
                        "orientación general.",
                        buttons=[btn("Continuar de todos modos", "age_continue"),
                                 btn("Ver consejos generales", "general_tips")])]
        return ask(state, "q1", ctx, prefix="¡Genial! Ahora quiero conocerte mejor.")

    if phase in ("q1", "q1_follow", "q2", "q3", "add_more"):
        return _exploration(state, text, ctx, had_concern)

    if phase in ("summary", "edit"):
        t = normalize(text)
        if t.startswith(("si", "ok", "de acuerdo", "esta bien", "correcto", "claro")):
            return _handle_action(state, "confirm_profile", None, ctx)
        if t.startswith("no") or "cambiar" in t:
            return ask(state, "edit", ctx)
        ans = analyze_answer(text, "comentario", cfg)
        used_ai = ans.pop("_ia", False)
        state["answers"][f"extra{len(state['answers'])}"] = ans
        recompute_profile(state)
        return _tag_ai(ask(state, "summary", ctx, prefix="Lo agregué a tu perfil."), used_ai)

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


def _exploration(state, text, ctx, had_concern):
    used_ai = []
    out = _exploration_inner(state, text, ctx, had_concern, used_ai)
    return _tag_ai(out, bool(used_ai))


def _exploration_inner(state, text, ctx, had_concern, used_ai):
    phase = state["phase"]
    cfg = ctx["cfg"]
    question = QUESTIONS.get(phase, "¿Qué más te gusta?")
    ans = analyze_answer(text, question, cfg, courses_question=(phase == "q2"))
    if ans.pop("_ia", False):
        used_ai.append(True)
    nothing = not ans["areas"] and not ans["keywords"] and not ans["fortalezas"] and not ans["cursos"]

    if (is_dont_know(text) or nothing) and phase in ("q1", "add_more") and state.get("retries", 0) < 2:
        state["retries"] = state.get("retries", 0) + 1
        if had_concern:
            return [msg("Cuando te sientas listo/a, cuéntame alguna actividad que disfrutes. Por ejemplo:",
                        chips=AREA_EXAMPLES)]
        return [msg("¡No te preocupes! A muchos les pasa. Piensa en lo que haces cuando nadie te pide nada. "
                    "¿Alguna de estas se parece a ti?", chips=AREA_EXAMPLES)]

    state["answers"][phase] = ans
    recompute_profile(state)

    if phase == "q1" and ans["keywords"]:
        kw = display_word(text, ans["keywords"][0])
        state["phase"] = "q1_follow"
        return [msg(f"¡Qué bien! ¿Qué es lo que más te gusta de “{kw}”? Por ejemplo, ¿crear, aprender, "
                    "compartirlo con otros, resolver retos?")]
    if state.pop("redo", False) or phase == "add_more":
        return ask(state, "summary", ctx, prefix="¡Gracias! Actualicé tu perfil.")
    nxt = {"q1": "q2", "q1_follow": "q2", "q2": "q3", "q3": "summary"}[phase]
    prefix = "¡Interesante!" if nxt != "summary" else "¡Gracias por contarme todo esto!"
    return ask(state, nxt, ctx, prefix=prefix)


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
