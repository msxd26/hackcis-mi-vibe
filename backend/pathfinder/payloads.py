"""Constructores de lo que ve la UI (tarjetas, detalle, comparación, guía familiar, sobremesa).

Son deterministas y usan SOLO los datos cargados: los comparten el agente Gemini y el modo básico por reglas.
"""
import copy
import re

import discovery as disc
import recommendation_engine as engine
from taxonomy import area_label
from textutil import normalize, to_number

from .state import PHASE_STEP, btn, msg


def discovery_payload(state):
    """Acto 2: primero los momentos (la historia), después el retrato. Sin carreras ni preocupaciones:
    los miedos se conversan en familia (acto 4), no se mezclan con «esto eres tú»."""
    infl = disc.influences(state)
    return {"type": "discovery",
            "data": {"nombre": state.get("name"),
                     "descubrimientos": [d for d in disc.discoveries(state) if d["tipo"] != "preocupacion"],
                     "momentos": disc.moments(state),
                     "voz": infl["lectura"] if infl else None}}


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


TIPO_LUGAR = {"Carrera universitaria": ("universidades", "públicas"), "Programa técnico": ("institutos", "públicos")}

# datos del catálogo que, si faltan, se dicen con claridad (nunca se rellenan)
OPTIONAL_DATA = [("becas", "becas"), ("ejemplos_instituciones", "instituciones de ejemplo y sus precios"),
                 ("insercion_laboral_meses", "cuánto se tarda en conseguir el primer empleo"),
                 ("costos_adicionales", "otros gastos (matrícula, materiales, uniformes)")]


def next_steps(c):
    """Siguientes pasos concretos para investigar, armados SOLO con lo que dice el catálogo."""
    nombre = c.get("nombre") or "esta opción"
    lugar, publicas = TIPO_LUGAR.get(c.get("tipo"), ("instituciones", "públicas"))
    steps = []
    if c.get("opcion_publica") == "Sí" or c.get("pension_mensual_min_soles_ref") == 0:
        steps.append(f"Busca qué {lugar} {publicas} de tu región ofrecen {nombre} y anota sus fechas de admisión.")
    else:
        steps.append(f"Busca dos {lugar} que ofrezcan {nombre} y compara su plan de estudios y su pensión.")
    if c.get("examen_admision") == "Sí":
        steps.append("Revisa cómo es el examen de admisión y qué cursos evalúa.")
    elif c.get("examen_admision") == "Depende de la institución":
        steps.append("Pregunta en cada institución si piden examen de admisión.")
    salidas = c.get("salidas_laborales") or []
    if salidas:
        steps.append(f"Conversa con alguien que trabaje en «{salidas[0].lower()}» y pregúntale cómo es su día.")
    return steps[:3]


def details_payload(c, carreras=None, encaje=None):
    lo, hi = c.get("pension_mensual_min_soles_ref"), c.get("pension_mensual_max_soles_ref")
    costo = {"rango": _cost_range(lo, hi), "examen_admision": c.get("examen_admision"),
             "costos_adicionales": c.get("costos_adicionales"), "ejemplos": c.get("ejemplos_instituciones")}
    if lo == 0:
        costo["explicacion"] = ("S/ 0 indica que existe una opción pública sin pensión mensual. Igual puede haber "
                                "otros gastos (matrícula, materiales, transporte): consúltalos en cada institución.")
    elif lo is not None and hi is not None and lo != hi:
        costo["explicacion"] = "La pensión cambia según la institución; el rango es referencial."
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
            "duracion_anios": c.get("duracion_anios"), "pension_min": lo, "pension_max": hi,
            "siguientes_pasos": next_steps(c),
            "faltan": [label for key, label in OPTIONAL_DATA if c.get(key) in (None, "", [])],
            # interpretación de PathFinder (si la opción fue recomendada): separada de los datos del catálogo
            "encaje": encaje,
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
        return [msg("Primero necesito tus recomendaciones.", buttons=[btn("Ver mis opciones de estudio", "show_results")])]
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
    fav_nombre = (state.get("favorito") or {}).get("nombre")
    # C1: cierre inequívoco tras la sobremesa, con la misma estructura que la ruta de guía
    resumen = (f"Exploraste tus opciones y conversaste con tu familia"
               f"{' sobre ' + fav_nombre if fav_nombre else ''}.")
    closing = msg(None, payload={"type": "closing_card",
                                 "data": {"resumen": resumen, "pasos": []}})
    return [msg(intro, payload={"type": "sobremesa", "data": data},
                buttons=[btn("📄 Guardar como guía familiar", "share")]),
            closing]


def family_options(state, prefix=None):
    # R2: texto introductorio que explica opcionalidad, quién usa el celular y qué se comparte
    intro = ("Esta parte es **opcional**. Si quieres conversarlo en casa, te ayudo a preparar un resumen "
             "con todo lo que descubriste: qué te interesa, por qué encaja con lo que contaste y qué "
             "preguntas pueden hacerse juntos. Solo se comparte lo que tú confirmaste; "
             "puedes compartirlo por mensaje, imprimirlo o mostrárselo en el celular.")
    return [msg((prefix + "\n\n" if prefix else "") + intro,
                buttons=[btn("📄 Preparar una guía para mi familia", "share"),
                         btn("📱 Pasar el celular a mi familia ahora", "sobremesa"),
                         btn("Ahora no, volver a mis opciones", "back_to_options")])]


def live_signals(state):
    """«Lo que voy descubriendo de ti»: señales reales (no carreras ni porcentajes) durante la conversación."""
    if PHASE_STEP.get(state["phase"], 1) not in (2, 3):
        return None
    senales = []
    for ans in state["answers"].values():
        senales += disc.moment_signals(ans) + list(ans.get("palabras") or [])
    senales = list(dict.fromkeys(senales))
    return senales or None


def _comparison_data(state, ctx):
    cols = []
    for r in state["recommendations"]:
        c = _career(ctx, r["id"])
        cols.append({"id": r["id"], "nombre": c.get("nombre"), "tipo": c.get("tipo"),
                     "duracion_anios": c.get("duracion_anios"),
                     "costo": _cost_range(c.get("pension_mensual_min_soles_ref"), c.get("pension_mensual_max_soles_ref")),
                     "pension_min": c.get("pension_mensual_min_soles_ref"),
                     "pension_max": c.get("pension_mensual_max_soles_ref"),
                     "examen_admision": c.get("examen_admision"),
                     "compatibilidad": r["compatibilidad"], "score": r["score"],
                     "opcion_publica": c.get("opcion_publica"),
                     "salidas": (c.get("salidas_laborales") or [])[:3]})
    return {"columnas": cols, "prioridades": state.get("priorities")}
