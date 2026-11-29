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
