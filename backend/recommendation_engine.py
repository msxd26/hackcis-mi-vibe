"""Motor de recomendación determinista (Req 3, 4, 6.6, 7.4, 10).

Solo usa las carreras cargadas (CSV/admin). No inventa datos: la IA, si está
activa, nunca decide qué carreras se recomiendan.
"""
from taxonomy import areas_for_career, area_label
from textutil import normalize


def _career_keywords(c):
    words = list(c.get("intereses_relacionados") or [])
    words += [c.get("nombre") or "", c.get("area") or ""]
    return [normalize(w) for w in words if w]


def score_career(career, profile):
    """Devuelve (puntaje 0-100, razones)."""
    d = score_detail(career, profile)
    return d["score"], d["razones"]


def score_detail(career, profile):
    """Puntaje 0-100, razones y qué intereses/fortalezas del estudiante coincidieron."""
    student_areas = set(profile.get("areas") or [])
    student_kw = [normalize(k) for k in (profile.get("keywords") or [])]
    strengths = [normalize(s) for s in (profile.get("fortalezas") or [])]

    c_areas = set(areas_for_career(career))
    c_kw = _career_keywords(career)
    c_str = [normalize(s) for s in (career.get("fortalezas_relacionadas") or [])]

    razones = []
    area_hits = student_areas & c_areas
    # una carrera enfocada (1 área) que coincide con un interés del estudiante cuenta como coincidencia plena
    area_score = (len(area_hits) / max(1, min(len(student_areas), len(c_areas), 2))) if student_areas else 0
    area_score = min(area_score, 1.0)
    if area_hits:
        razones.append("Coincide con tu interés en " + ", ".join(area_label(a).lower() for a in sorted(area_hits)))

    kw_hits = sorted({k for k in student_kw if any(k in w or w.startswith(k) for w in c_kw)})
    kw_score = min(len(kw_hits) / 2, 1.0)
    shown = []
    if kw_hits:
        # mostrar las palabras de la propia carrera ("diseño"), no las raíces internas ("disen")
        shown = [w for w in (career.get("intereses_relacionados") or [])
                 if any(k in normalize(w) for k in kw_hits)]
        razones.append("Relacionada con: " + ", ".join((shown or kw_hits)[:4]))

    student_courses = {normalize(x) for x in (profile.get("cursos") or [])}
    c_courses = {normalize(x) for x in (career.get("cursos_relacionados") or [])}
    course_hits = sorted(student_courses & c_courses)
    course_score = min(len(course_hits), 1.0) if course_hits else 0.0
    if course_hits:
        names = [x for x in (career.get("cursos_relacionados") or []) if normalize(x) in course_hits]
        razones.append("Usa cursos que te gustan: " + ", ".join(names))

    # pesos: el área manda; palabras clave, cursos y fortalezas afinan
    weights = {"area": 0.5, "kw": 0.3}
    scores = {"area": area_score, "kw": kw_score}
    if c_courses and student_courses:
        weights["course"], scores["course"] = 0.1, course_score
    st_hits = []
    if c_str:
        st_hits = sorted({s for s in strengths if any(s[:6] in w for w in c_str)})
        if st_hits:
            razones.append("Aprovecha tus fortalezas: " + ", ".join(st_hits))
        weights["str"], scores["str"] = 0.2, min(len(st_hits) / 2, 1.0)
    total = sum(weights[k] * scores[k] for k in weights) / sum(weights.values())
    if area_score == 0 and kw_score == 0:
        total = min(total, 0.25)  # solo coincidir en cursos no basta para "media"
    intereses = list(dict.fromkeys(shown or [area_label(a) for a in sorted(area_hits)]))
    fortalezas = [s for s in (profile.get("fortalezas") or []) if normalize(s) in st_hits]
    cursos = [x for x in (career.get("cursos_relacionados") or []) if normalize(x) in course_hits]
    return {"score": round(total * 100), "razones": razones, "intereses": intereses[:3], "fortalezas": fortalezas[:3],
            "cursos": cursos[:2]}


def evidence(career, answers, limit=3):
    """«Por lo que dijiste»: las frases del propio estudiante que sostienen esta carrera, con sus señales."""
    out = []
    for ans in answers.values():
        text = (ans.get("text") or "").strip()
        if not text:
            continue
        d = score_detail(career, {k: ans.get(k) or [] for k in ("areas", "keywords", "fortalezas", "cursos")})
        senales = list(dict.fromkeys(d["intereses"] + d["fortalezas"] + d["cursos"]))
        if senales:
            out.append({"frase": text if len(text) <= 90 else text[:87].rstrip() + "…", "senales": senales[:3]})
    return out[:limit]


def compat_level(score, cfg):
    if score >= float(cfg.get("umbral_alta") or 60):
        return "alta"
    if score >= float(cfg.get("umbral_media") or 30):
        return "media"
    return "baja"


def _cost_for_budget(career, cfg):
    key = "pension_mensual_max_soles_ref" if cfg.get("budget_filter_mode") == "max" else "pension_mensual_min_soles_ref"
    return career.get(key)


def is_affordable(career, budget, cfg):
    if budget is None:
        return True
    cost = _cost_for_budget(career, cfg)
    return cost is None or cost <= budget


def has_enough_info(profile):
    """Req 3.4: hace falta al menos un área o dos palabras clave."""
    return bool(profile.get("areas")) or len(profile.get("keywords") or []) >= 2


def generate_recommendations(profile, carreras, cfg):
    if not carreras:
        return {"status": "sin_datos", "recommendations": []}
    if not has_enough_info(profile):
        return {"status": "info_insuficiente", "recommendations": []}

    n = int(cfg.get("num_recomendaciones") or 3)
    n = max(n, 3)  # Req 4.1: al menos 3
    budget = profile.get("presupuesto")
    economic = bool(profile.get("preocupacion_economica"))
    prefers_short = bool(profile.get("prefiere_corta"))

    scored = []
    for c in carreras:
        detail = score_detail(c, profile)
        score, razones = detail["score"], detail["razones"]
        affordable = is_affordable(c, budget, cfg)
        bonus = 0
        if economic and (c.get("opcion_publica") == "Sí" or c.get("becas")):
            bonus += 10
        if economic and (c.get("pension_mensual_min_soles_ref") == 0):
            bonus += 5
        if prefers_short and (c.get("duracion_anios") or 99) <= 3:
            bonus += 10
        rank = min(score + bonus, 100) if score > 0 else 0
        min_cost = c.get("pension_mensual_min_soles_ref")
        scored.append({"career": c, "score": score, "rank": rank, "bonus": bonus, "razones": razones,
                       "affordable": affordable, "detail": detail, "neg_cost": -(min_cost if min_cost is not None else 10**6)})

    budget_filter = budget is not None or economic
    # desempate: bonificaciones (pública/beca/corta) y, con preocupación económica, menor pensión
    scored.sort(key=lambda s: (s["affordable"] if budget_filter else True, s["rank"], s["score"], s["bonus"],
                               s["neg_cost"] if budget_filter else 0), reverse=True)

    good = [s for s in scored if compat_level(s["score"], cfg) in ("alta", "media")]
    if budget_filter:
        good_aff = [s for s in good if s["affordable"]]
        chosen = good_aff[:n]
    else:
        chosen = good[:n]
    # Req 4.2: completar hasta n con el resto (asequibles primero, luego baja compatibilidad)
    for s in scored:
        if len(chosen) >= n:
            break
        if s not in chosen:
            chosen.append(s)

    recs = [_rec(s["career"], s["detail"], s["affordable"], cfg) for s in chosen]
    return {
        "status": "ok",
        "recommendations": recs,
        "filtro_presupuesto": budget if budget is not None else None,
        "filtro_economico": economic,
        "fuera_de_presupuesto": [r["id"] for r in recs if not r["dentro_presupuesto"]],
    }


def _rec(c, detail, affordable, cfg):
    return {
        "id": c.get("id"),
        "nombre": c.get("nombre"),
        "tipo": c.get("tipo"),
        "area": c.get("area"),
        "duracion_anios": c.get("duracion_anios"),
        "pension_min": c.get("pension_mensual_min_soles_ref"),
        "pension_max": c.get("pension_mensual_max_soles_ref"),
        "opcion_publica": c.get("opcion_publica"),
        "score": detail["score"],
        "compatibilidad": compat_level(detail["score"], cfg),
        "razones": detail["razones"],
        "intereses_match": detail["intereses"],
        "fortalezas_match": detail["fortalezas"],
        "dentro_presupuesto": affordable,
    }


def recommendation_for(career, profile, cfg):
    """Tarjeta de un camino concreto (el que eligió el agente), con el mismo esquema que generate_recommendations."""
    return _rec(career, score_detail(career, profile), is_affordable(career, profile.get("presupuesto"), cfg), cfg)


def ranking(profile, carreras, limit=8):
    """Candidatos del motor (puntaje > 0, de mayor a menor) para darle contexto al agente."""
    scored = [(score_detail(c, profile), c) for c in carreras]
    scored = [(d, c) for d, c in scored if d["score"] > 0]
    scored.sort(key=lambda x: x[0]["score"], reverse=True)
    return [{"id": c.get("id"), "nombre": c.get("nombre"), "puntaje": d["score"], "razones": d["razones"][:2]}
            for d, c in scored[:limit]]


def best_fit(recs, priorities):
    """Req 6.4-6.6. priorities: {costo, duracion, compatibilidad} de 1 a 5."""
    if not recs:
        return {"ranking": [], "mejor": None}
    def weight(k):
        v = priorities.get(k)
        try:
            return max(0, min(5, int(v)))
        except (TypeError, ValueError):
            return 3
    w = {k: weight(k) for k in ("costo", "duracion", "compatibilidad")}
    if sum(w.values()) == 0:
        w = {"costo": 1, "duracion": 1, "compatibilidad": 1}

    def norm(values, invert):
        vals = [v for v in values if v is not None]
        lo, hi = (min(vals), max(vals)) if vals else (0, 0)
        out = []
        for v in values:
            if v is None or hi == lo:
                out.append(0.5 if v is None else 1.0)
            else:
                x = (v - lo) / (hi - lo)
                out.append(1 - x if invert else x)
        return out

    def avg_cost(r):
        lo, hi = r.get("pension_min"), r.get("pension_max")
        if lo is None and hi is None:
            return None
        return ((lo or 0) + (hi if hi is not None else lo)) / 2

    costs = norm([avg_cost(r) for r in recs], invert=True)
    durs = norm([r.get("duracion_anios") for r in recs], invert=True)
    comps = norm([r.get("score") for r in recs], invert=False)
    total_w = sum(w.values())
    ranking = []
    for i, r in enumerate(recs):
        val = (w["costo"] * costs[i] + w["duracion"] * durs[i] + w["compatibilidad"] * comps[i]) / total_w
        ranking.append({"id": r["id"], "nombre": r["nombre"], "ajuste": round(val * 100)})
    ranking.sort(key=lambda x: x["ajuste"], reverse=True)
    top = max(w, key=w.get)
    motivo = {"costo": "te importa mucho el costo", "duracion": "prefieres una duración más corta",
              "compatibilidad": "priorizas lo que más se parece a ti"}[top]
    return {"ranking": ranking, "mejor": ranking[0], "motivo": motivo, "pesos": w}
