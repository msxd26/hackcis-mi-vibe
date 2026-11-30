import chatbot_engine as bot


def make_ctx(carreras, cfg, perfiles=None):
    return {"carreras": carreras, "cfg": cfg, "perfiles": perfiles or []}


def turn(state, ctx, **kw):
    return bot.handle(state, ctx=ctx, **kw)


def at(phase, **extra):
    st = bot.new_state()
    st.update(phase=phase, name="Leo", age=16, **extra)
    return st


def run_sofia(ctx):
    r = turn(None, ctx, action="init")
    assert r["progress"]["step"] == 1
    r = turn(r["state"], ctx, action="start")
    r = turn(r["state"], ctx, message="Me llamo Sofía")
    assert r["state"]["name"] == "Sofía"
    r = turn(r["state"], ctx, message="16")
    assert r["state"]["phase"] == "q1" and r["progress"]["step"] == 2
    r = turn(r["state"], ctx, message="me gusta dibujar y crear cosas en la computadora")
    assert r["state"]["phase"] == "q1_follow"
    r = turn(r["state"], ctx, message="diseñar logos y páginas web")
    r = turn(r["state"], ctx, message="Arte y computación")
    r = turn(r["state"], ctx, message="cuando diseño algo creativo")
    assert r["state"]["phase"] == "summary" and r["progress"]["step"] == 3
    r = turn(r["state"], ctx, action="confirm_profile")
    assert r["state"]["phase"] == "ask_budget"
    return turn(r["state"], ctx, action="budget", value=1000)


def test_full_flow(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    assert r["state"]["phase"] == "results"
    recs = [m["payload"] for m in r["messages"] if "payload" in m][0]["data"]
    assert len(recs) >= 3
    assert r["messages"][0]["text"].startswith("Estoy buscando")

    r = turn(r["state"], ctx, action="details", value=recs[0]["id"])
    d = r["messages"][0]["payload"]["data"]
    assert {"requisitos", "duracion", "costo", "salidas"} <= set(d)
    r = turn(r["state"], ctx, action="details", value=recs[1]["id"])
    assert any(b["action"] == "compare" for m in r["messages"] for b in m.get("buttons", []))

    r = turn(r["state"], ctx, action="priorities", value={"costo": 5, "duracion": 1, "compatibilidad": 1})
    assert "mejor ajustado" in r["messages"][0]["text"]

    r = turn(r["state"], ctx, action="share")
    summ = r["messages"][0]["payload"]["data"]
    assert "guía informativa" in summ["text"]
    assert 3 <= len(summ["preguntas"]) <= 5
    assert r["progress"]["step"] == 5


def test_age_out_of_range(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(at("ask_age"), ctx, message="12")
    assert r["state"]["phase"] == "age_out"
    assert "15 a 17" in r["messages"][0]["text"]


def test_invalid_name(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(at("ask_name"), ctx, message="x")
    assert r["state"]["phase"] == "ask_name"


def test_dont_know_offers_examples(carreras, cfg):
    r = turn(at("q1"), make_ctx(carreras, cfg), message="no sé")
    assert r["state"]["phase"] == "q1" and r["messages"][-1].get("chips")


def test_emotional_validation_and_economic_flag(carreras, cfg):
    perfiles = [{"id": "P05", "edad": 16, "ciudad": "Piura", "preocupacion": "elegir mal y perder dinero"},
                {"id": "P08", "edad": 16, "ciudad": "Chiclayo", "preocupacion": "la presión familiar por estudiar medicina"}]
    r = turn(at("q1"), make_ctx(carreras, cfg, perfiles),
             message="tengo miedo de elegir mal y no tenemos plata, me gusta cuidar personas")
    texts = " ".join(m["text"] for m in r["messages"])
    assert "Es completamente normal" in texts
    assert "Piura" in texts and "elegir mal y perder dinero" in texts  # ejemplo real de perfiles (Req 7.2)
    assert r["state"]["profile"]["preocupacion_economica"] is True


def test_back_and_edit(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    assert turn(at("q2"), ctx, action="back")["state"]["phase"] == "q1"
    st = at("summary", answers={"q2": {"text": "arte", "areas": ["arte_diseno"], "keywords": ["arte"], "fortalezas": []}})
    bot.recompute_profile(st)
    r = turn(st, ctx, action="redo", value="q2")
    assert r["state"]["profile"]["areas"] == [] and r["state"]["phase"] == "q2"
    r = turn(r["state"], ctx, message="matemática")
    assert r["state"]["phase"] == "summary"


def test_no_data_message(cfg):
    st = at("ask_budget")
    st["profile"]["areas"] = ["arte_diseno"]
    r = turn(st, make_ctx([], cfg), action="budget", value=None)
    assert r["state"]["phase"] == "no_data"


def test_lucia_scenario_money_words_are_not_interests(carreras, cfg):
    r = turn(at("q1"), make_ctx(carreras, cfg),
             message="me gusta ayudar a las personas y cuidar a mi abuelita, pero no tenemos mucha plata")
    p = r["state"]["profile"]
    assert p["preocupacion_economica"] is True
    assert "negocios" not in p["areas"] and "social" in p["areas"] and "salud" in p["areas"]


def test_redes_sociales_is_communication_not_social():
    from taxonomy import detect_areas
    areas, _ = detect_areas("me encantan las redes sociales")
    assert "comunicacion" in areas and "social" not in areas


def test_family_pressure_uses_matching_profile(carreras, cfg):
    perfiles = [{"id": "P05", "edad": 16, "ciudad": "Piura", "preocupacion": "elegir mal y perder dinero"},
                {"id": "P08", "edad": 16, "ciudad": "Chiclayo", "preocupacion": "la presión familiar por estudiar medicina"}]
    r = turn(at("q1"), make_ctx(carreras, cfg, perfiles), message="mis papás quieren que estudie medicina")
    assert "Chiclayo" in r["messages"][0]["text"]


def test_courses_detected_in_q2(carreras, cfg):
    r = turn(at("q2"), make_ctx(carreras, cfg), message="me gusta arte y mate")
    assert set(r["state"]["profile"]["cursos"]) == {"Arte y Cultura", "Matemática"}


def test_trailing_space_keywords_do_not_overmatch():
    from taxonomy import detect_areas, detect_courses
    assert "naturaleza" not in detect_areas("marketing")[0]          # "mar " ≠ "marketing"
    assert "arte_diseno" not in detect_areas("videojuegos")[0]       # "video " ≠ "videojuegos"
    assert detect_courses("Ciencias Sociales, Inglés") == ["Ciencias Sociales", "Inglés"]


def test_course_names_are_not_interests(carreras, cfg):
    r = turn(at("q2"), make_ctx(carreras, cfg), message="Ciencia y Tecnología y Educación para el Trabajo")
    p = r["state"]["profile"]
    assert p["areas"] == [] and set(p["cursos"]) == {"Ciencia y Tecnología", "Educación para el Trabajo"}


def test_example_profile_closest_to_what_student_said(carreras, cfg):
    perfiles = [{"id": "P02", "edad": 15, "ciudad": "Arequipa", "preocupacion": "no saber si aguantará una carrera larga"},
                {"id": "P10", "edad": 15, "ciudad": "Lima", "preocupacion": "sentir que todos ya decidieron menos él o ella"}]
    r = turn(at("q1"), make_ctx(carreras, cfg, perfiles), message="siento que todos ya decidieron menos yo")
    assert "Lima" in r["messages"][0]["text"]


def test_family_pressure_does_not_trigger_salary_message(carreras, cfg):
    assert bot.detect_concerns("mis papás piensan que el diseño no da trabajo") == ["presion_familiar"]
    assert "roi" in bot.detect_concerns("¿cuánto gana un diseñador?")


def test_followup_uses_students_own_word(carreras, cfg):
    r = turn(at("q1"), make_ctx(carreras, cfg), message="me gusta dibujar")
    assert "“dibujar”" in r["messages"][0]["text"]


def test_region_question(carreras, cfg):
    r = turn(at("results"), make_ctx(carreras, cfg), message="¿hay esto en mi ciudad?")
    assert "no tengo filtros por ubicación" in r["messages"][0]["text"]


# ---------------------------------------------------------------- spec-req "versión ganadora"

def _payload(r, kind):
    return next(m["payload"]["data"] for m in r["messages"] if m.get("payload", {}).get("type") == kind)


def test_live_signals_grow_while_talking(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(None, ctx, action="init")
    assert r["compat"] is None  # paso 1: aún no hay perfil
    r = turn(r["state"], ctx, action="start")
    r = turn(r["state"], ctx, message="Sofía")
    r = turn(r["state"], ctx, message="16")
    assert r["compat"] is None
    r = turn(r["state"], ctx, message="me gusta dibujar")
    first = len(r["compat"]["senales"])
    assert first > 0 and r["compat"]["top"]
    r = turn(r["state"], ctx, message="diseñar logos y páginas web")
    assert len(r["compat"]["senales"]) > first  # cada respuesta suma señales reales
    assert "certeza" not in r["compat"]  # sin porcentajes cosméticos


def test_asking_how_well_i_fit_shows_bar(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = at("q2")
    st["profile"]["areas"] = ["arte"]
    st["profile"]["keywords"] = ["dibuj"]
    r = turn(st, ctx, message="¿Qué tanto me adapta?")
    assert _payload(r, "compat")["score"] > 0
    assert r["state"]["phase"] == "q2"  # no cuenta como respuesta


def test_recommendations_have_family_card_and_roadmap(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    recs = _payload(r, "recommendations")
    for rec in recs:
        assert rec["tarjeta_familia"]
        assert "intereses_match" in rec and "fortalezas_match" in rec
    rm = _payload(r, "roadmap")
    assert rm["hoy"] and rm["semana"] and rm["mes"]
    assert recs[0]["nombre"] in " ".join(rm["semana"] + rm["mes"])  # {carrera} reemplazado
    summ = _payload(turn(r["state"], ctx, action="share"), "family_summary")
    assert "¿Da trabajo?" in summ["text"] and "ESTA SEMANA" in summ["text"]
    assert "Cuando dijiste" in summ["text"]  # la guía usa las palabras del estudiante


def test_family_card_uses_only_loaded_data(carreras):
    by_id = {c["id"]: c for c in carreras}
    card = bot.family_card(by_id["T3"], carreras)  # Enfermería: opción pública, sin inserción laboral
    assert "opción pública" in card
    assert "meses" not in card  # no inventa inserción laboral si el campo está vacío
    assert card.count(".") <= 3
    assert "meses" in bot.family_card({**by_id["T3"], "insercion_laboral_meses": 6.0}, carreras)
    assert "más corto" in bot.family_card(by_id["T1"], [*carreras, {"id": "X", "nombre": "Diseño Técnico",
                                                                  "tipo": "Programa técnico", "area": "Arte y diseño",
                                                                  "duracion_anios": 3}])


def test_roadmap_variations(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = at("results", recommendations=[{"id": "T3", "nombre": "Enfermería"}])
    st["profile"]["preocupaciones"] = ["presion_familiar", "miedo_error"]
    st["profile"]["preocupacion_economica"] = True
    rm = bot.roadmap(st, ctx)
    assert rm["hoy"][0] == cfg["roadmap_familiar"]
    assert cfg["roadmap_economica"] in " ".join(rm["semana"])
    assert cfg["roadmap_indeciso"] in " ".join(rm["semana"])
    assert len(rm["semana"]) <= 3


# ---------------------------------------------------------------- «decisiones que puedes defender»

def test_each_recommendation_quotes_the_student(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    recs = _payload(run_sofia(ctx), "recommendations")
    top = recs[0]
    assert top["evidencia"], "la recomendación principal debe citar lo que dijo el estudiante"
    said = {"me gusta dibujar y crear cosas en la computadora", "diseñar logos y páginas web", "Arte y computación",
            "cuando diseño algo creativo"}
    assert all(e["frase"] in said and e["senales"] for e in top["evidencia"])
    assert top["senales"] == len({x for e in top["evidencia"] for x in e["senales"]})


def test_mirror_summary_uses_students_words(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(None, ctx, action="init")
    for step in [dict(action="start"), dict(message="Sofía"), dict(message="16"),
                 dict(message="me gusta dibujar"), dict(message="diseñar logos"), dict(message="Arte y Cultura"),
                 dict(message="cuando diseño algo creativo")]:
        r = turn(r["state"], ctx, **step)
    assert r["state"]["phase"] == "summary"
    assert "Cuando dijiste “me gusta dibujar”" in r["messages"][-1]["text"]


def test_favorite_then_sobremesa_flow(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    t1 = next(x for x in _payload(r, "recommendations") if x["id"] == "T1")  # Diseño Gráfico (S/ 600+, 5 años)
    r = turn(r["state"], ctx, action="family_prep")
    assert any(b["action"] == "favorite" for m in r["messages"] for b in m.get("buttons", []))
    r = turn(r["state"], ctx, action="favorite", value=t1["id"])
    assert r["state"]["phase"] == "why_fav"
    r = turn(r["state"], ctx, message="quiero crear marcas que la gente recuerde")
    assert r["state"]["favorito"]["frase"].startswith("quiero crear marcas")
    assert any(b["action"] == "sobremesa" for m in r["messages"] for b in m.get("buttons", []))

    r = turn(r["state"], ctx, action="sobremesa")
    form = _payload(r, "sobremesa_form")
    assert {w["id"] for w in form["preocupaciones"]} >= {"trabajo", "costo", "duracion"}

    r = turn(r["state"], ctx, action="sobremesa_result",
             value={"preocupaciones": ["trabajo", "costo", "lejos"], "presupuesto": 400, "quien": "Papá"})
    data = _payload(r, "sobremesa")
    assert data["estudiante"]["frase"].startswith("quiero crear marcas")
    temas = {d["tema"]: d["texto"] for d in data["datos"]}
    assert "diseñador de marca" in temas["Que no consiga trabajo"].lower()  # salidas reales del CSV
    assert "supera" in temas["Que sea muy caro"]  # S/ 600 > S/ 400
    assert "no tenemos datos por ubicación" in temas["Que tenga que estudiar lejos"].lower()  # honesto
    assert data["cumple"] is False
    alt = data["alternativa"]
    assert alt and alt["id"] != "T1"
    assert next(c for c in carreras if c["id"] == alt["id"])["pension_mensual_min_soles_ref"] <= 400

    guia = _payload(turn(r["state"], ctx, action="share"), "family_summary")["text"]
    assert "quiero crear marcas" in guia and "LO QUE CONVERSAMOS EN FAMILIA" in guia and "S/ 400" in guia


def test_sobremesa_when_favorite_already_fits(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    r = turn(r["state"], ctx, action="favorite", value="T2")  # Desarrollo Web: S/ 350, 3 años
    r = turn(r["state"], ctx, action="fav_skip")
    r = turn(r["state"], ctx, action="sobremesa_result", value={"preocupaciones": ["costo", "duracion"], "presupuesto": 1000})
    data = _payload(r, "sobremesa")
    assert data["cumple"] is True and data["alternativa"] is None


def test_roadmap_is_short_and_personal(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = at("results", recommendations=[{"id": "T1", "nombre": "Diseño Gráfico"}],
            favorito={"id": "T1", "nombre": "Diseño Gráfico", "frase": "me encanta crear"})
    rm = bot.roadmap(st, ctx)
    assert all(len(rm[k]) <= 2 for k in ("hoy", "semana", "mes"))
    assert "Diseño Gráfico" in rm["hoy"][0] and "me encanta crear" in rm["hoy"][0]
