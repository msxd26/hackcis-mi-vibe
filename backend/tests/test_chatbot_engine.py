import pytest

import chatbot_engine as bot


def make_ctx(carreras, cfg, perfiles=None):
    return {"carreras": carreras, "cfg": cfg, "perfiles": perfiles or []}


def turn(state, ctx, **kw):
    return bot.handle(state, ctx=ctx, **kw)


def at(phase, **extra):
    st = bot.new_state()
    st.update(phase=phase, name="Leo", age=16, **extra)
    return st


SOFIA = ["me gusta dibujar y crear cosas en la computadora", "diseñar logos y páginas web",
         "cuando diseñé el afiche del colegio, organicé al grupo y quedó increíble",
         "busco tutoriales y lo pruebo hasta que sale",
         "tener libertad para crear mis propias cosas"]


def run_sofia(ctx, answers=SOFIA):
    r = turn(None, ctx, action="init")
    assert r["progress"]["step"] == 1
    r = turn(r["state"], ctx, action="start")
    r = turn(r["state"], ctx, message="Me llamo Sofía")
    assert r["state"]["name"] == "Sofía"
    r = turn(r["state"], ctx, message="16")
    assert r["state"]["phase"] == "ask_stage"
    r = turn(r["state"], ctx, action="stage", value="escolar")
    assert r["state"]["phase"] == "explore" and r["progress"]["step"] == 2 and r["state"]["etapa"] == "escolar"
    for a in answers:
        if r["state"]["phase"] != "explore":
            break
        r = turn(r["state"], ctx, message=a)
    assert r["state"]["phase"] == "discover" and r["progress"]["step"] == 3
    r = turn(r["state"], ctx, action="confirm_profile")
    assert r["state"]["phase"] == "results" and r["progress"]["step"] == 4  # sin pregunta de dinero en medio
    return r


def share(state, ctx, budget=1000):
    """Acto 4: la primera vez, la guía familiar pregunta el presupuesto (opcional)."""
    r = turn(state, ctx, action="share")
    if r["state"]["phase"] == "ask_budget":
        assert r["progress"]["step"] == 5
        r = turn(r["state"], ctx, action="budget", value=budget)
    return r


def test_full_flow(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    assert r["state"]["phase"] == "results"
    recs = [m["payload"] for m in r["messages"] if "payload" in m][0]["data"]
    assert len(recs) >= 3
    assert r["messages"][0]["text"].startswith("¡Qué bueno que te reconozcas!")
    assert all(rec["porque"] for rec in recs)
    # resultados livianos: solo los caminos (sin influencias ni roadmap todavía)
    types = [m["payload"]["type"] for m in r["messages"] if "payload" in m]
    assert types == ["recommendations"]

    r = turn(r["state"], ctx, action="details", value=recs[0]["id"])
    d = r["messages"][0]["payload"]["data"]
    assert {"requisitos", "duracion", "costo", "salidas", "vida", "reality", "gps"} <= set(d)
    assert d["vida"]["dia"] and d["vida"]["personas"]
    assert any(b["action"] == "favorite" for b in r["messages"][0]["buttons"])
    r = turn(r["state"], ctx, action="details", value=recs[1]["id"])
    assert any(b["action"] == "compare" for m in r["messages"] for b in m.get("buttons", []))

    r = turn(r["state"], ctx, action="priorities", value={"costo": 5, "duracion": 1, "compatibilidad": 1})
    assert "mejor se ajusta" in r["messages"][0]["text"]

    r = share(r["state"], ctx)
    summ = _payload(r, "family_summary")
    assert "guía informativa" in summ["text"]
    assert 3 <= len(summ["preguntas"]) <= 5
    assert r["progress"]["step"] == 5


def test_age_out_of_range(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(at("ask_age"), ctx, message="12")
    assert r["state"]["phase"] == "age_out"
    assert "15 a 20" in r["messages"][0]["text"]
    r = turn(r["state"], ctx, action="age_continue")
    assert r["state"]["phase"] == "ask_stage"


@pytest.mark.parametrize("text,etapa", [("ya terminé el colegio", "egresado"), ("estoy en quinto", "escolar"),
                                        ("egresé el año pasado", "egresado")])
def test_stage_from_text(carreras, cfg, text, etapa):
    r = turn(at("ask_stage"), make_ctx(carreras, cfg), message=text)
    assert r["state"]["etapa"] == etapa and r["state"]["phase"] == "explore"


def test_stage_needs_an_answer(carreras, cfg):
    r = turn(at("ask_stage"), make_ctx(carreras, cfg), message="mmm")
    assert r["state"]["phase"] == "ask_stage" and r["messages"][0]["buttons"]


def test_invalid_name(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(at("ask_name"), ctx, message="x")
    assert r["state"]["phase"] == "ask_name"


def explore(**extra):
    st = at("explore", **extra)
    st["current_q"] = {"id": "disfrute", "text": "¿Qué fue lo último que disfrutaste?"}
    st["asked"] = ["disfrute"]
    return st


def test_dont_know_offers_examples(carreras, cfg):
    r = turn(explore(), make_ctx(carreras, cfg), message="no sé")
    assert r["state"]["phase"] == "explore" and r["messages"][-1].get("chips")
    assert r["state"]["turn"] == 0  # no avanzamos hasta tener al menos un interés


def test_emotional_validation_and_economic_flag(carreras, cfg):
    perfiles = [{"id": "P05", "edad": 16, "ciudad": "Piura", "preocupacion": "elegir mal y perder dinero"},
                {"id": "P08", "edad": 16, "ciudad": "Chiclayo", "preocupacion": "la presión familiar por estudiar medicina"}]
    r = turn(explore(), make_ctx(carreras, cfg, perfiles),
             message="tengo miedo de elegir mal y no tenemos plata, me gusta cuidar personas")
    texts = " ".join(m["text"] for m in r["messages"])
    assert "Es completamente normal" in texts
    assert "Piura" in texts and "elegir mal y perder dinero" in texts  # ejemplo real de perfiles (Req 7.2)
    assert r["state"]["profile"]["preocupacion_economica"] is True


def test_back_and_add_more(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = at("discover", answers={"t1": {"text": "dibujar", "areas": ["arte_diseno"], "keywords": ["dibuj"],
                                        "fortalezas": ["comunicación visual"]}})
    bot.recompute_profile(st)
    assert turn(st, ctx, action="back")["state"]["phase"] == "explore"
    r = turn(st, ctx, action="add_more")
    assert r["state"]["phase"] == "add_more"
    r = turn(r["state"], ctx, message="también me gusta ayudar a mis amigos con sus problemas")
    assert r["state"]["phase"] == "discover" and "social" in r["state"]["profile"]["areas"]


def test_no_data_message(cfg):
    st = at("ask_budget")
    st["profile"]["areas"] = ["arte_diseno"]
    r = turn(st, make_ctx([], cfg), action="budget", value=None)
    assert r["state"]["phase"] == "no_data"


def test_lucia_scenario_money_words_are_not_interests(carreras, cfg):
    r = turn(explore(), make_ctx(carreras, cfg),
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
    r = turn(explore(), make_ctx(carreras, cfg, perfiles), message="mis papás quieren que estudie medicina")
    assert "Chiclayo" in r["messages"][0]["text"]


def test_courses_detected_when_mentioned(carreras, cfg):
    r = turn(explore(), make_ctx(carreras, cfg), message="me gusta arte y mate")
    assert set(r["state"]["profile"]["cursos"]) == {"Arte y Cultura", "Matemática"}


def test_trailing_space_keywords_do_not_overmatch():
    from taxonomy import detect_areas, detect_courses
    assert "naturaleza" not in detect_areas("marketing")[0]          # "mar " ≠ "marketing"
    assert "arte_diseno" not in detect_areas("videojuegos")[0]       # "video " ≠ "videojuegos"
    assert detect_courses("Ciencias Sociales, Inglés") == ["Ciencias Sociales", "Inglés"]


def test_example_profile_closest_to_what_student_said(carreras, cfg):
    perfiles = [{"id": "P02", "edad": 15, "ciudad": "Arequipa", "preocupacion": "no saber si aguantará una carrera larga"},
                {"id": "P10", "edad": 15, "ciudad": "Lima", "preocupacion": "sentir que todos ya decidieron menos él o ella"}]
    r = turn(explore(), make_ctx(carreras, cfg, perfiles), message="siento que todos ya decidieron menos yo")
    assert "Lima" in r["messages"][0]["text"]


def test_family_pressure_does_not_trigger_salary_message(carreras, cfg):
    assert bot.detect_concerns("mis papás piensan que el diseño no da trabajo") == ["presion_familiar"]
    assert "roi" in bot.detect_concerns("¿cuánto gana un diseñador?")


def test_adaptive_followup_deepens_with_students_own_word(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(explore(), ctx, message="me gusta reparar cosas en mi casa")
    q = r["state"]["current_q"]
    assert q["id"] == "deepen:ingenieria"  # «reparar» → curiosidad técnica, resolución de problemas
    assert "«reparar»" in r["messages"][-1]["text"]
    r2 = turn(explore(), ctx, message="me gusta editar videos")
    assert r2["state"]["current_q"]["id"] == "deepen:arte_diseno"  # mismo inicio, otro camino


def test_no_fixed_questionnaire_and_bounded_length(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(explore(), ctx, message="me gusta jugar fútbol")
    asked = []
    while r["state"]["phase"] == "explore":
        asked.append(r["state"]["current_q"]["id"])
        r = turn(r["state"], ctx, message="me gusta organizar al equipo y que todos jueguen bien")
    assert bot.MIN_TURNS <= r["state"]["turn"] <= bot.MAX_TURNS
    assert len(asked) == len(set(asked))  # nunca repite una pregunta
    assert r["state"]["phase"] == "discover"


def test_student_can_finish_early_after_min_turns(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = explore()
    for m in ["me gusta dibujar", "cuando diseñé el afiche", "organizo al grupo"]:
        st = turn(st, ctx, message=m)["state"]
    assert st["phase"] == "explore"
    assert turn(st, ctx, message="ya, muéstrame qué descubriste")["state"]["phase"] == "discover"


def test_rules_mode_deepens_without_ai(carreras, cfg):
    """El modo básico es 100 % determinista: profundiza en lo que contó con el banco de preguntas."""
    r = turn(explore(), make_ctx(carreras, cfg), message="me gusta dibujar")
    assert r["state"]["current_q"]["id"] == "deepen:arte_diseno"
    assert not any(m.get("ia") for m in r["messages"])


def test_region_question(carreras, cfg):
    r = turn(at("results"), make_ctx(carreras, cfg), message="¿hay esto en mi ciudad?")
    assert "no tengo filtros por ubicación" in r["messages"][0]["text"]


# ---------------------------------------------------------------- spec-req "versión ganadora"

def _payload(r, kind):
    return next(m["payload"]["data"] for m in r["messages"] if m.get("payload", {}).get("type") == kind)


def test_live_signals_grow_while_talking(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = turn(None, ctx, action="init")
    assert r["senales"] is None  # paso 1: aún no hay perfil
    r = turn(r["state"], ctx, action="start")
    r = turn(r["state"], ctx, message="Sofía")
    r = turn(r["state"], ctx, message="16")
    r = turn(r["state"], ctx, message="sigo en el colegio")
    assert r["state"]["phase"] == "explore" and r["senales"] is None
    r = turn(r["state"], ctx, message="me gusta dibujar")
    first = len(r["senales"])
    assert first > 0
    r = turn(r["state"], ctx, message="diseñar logos y páginas web")
    assert len(r["senales"]) > first  # cada respuesta suma señales reales
    assert "compat" not in r  # durante la conversación no se muestran carreras


def test_recommendations_have_family_card_and_roadmap(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    recs = _payload(r, "recommendations")
    for rec in recs:
        assert rec["tarjeta_familia"]
        assert "intereses_match" in rec and "fortalezas_match" in rec
    r = share(r["state"], ctx)
    rm = _payload(r, "roadmap")  # los próximos pasos cierran el acto familiar
    assert rm["hoy"] and rm["semana"] and rm["mes"]
    assert recs[0]["nombre"] in " ".join(rm["semana"] + rm["mes"])  # {carrera} reemplazado
    summ = _payload(r, "family_summary")
    assert "¿Da trabajo?" in summ["text"] and "ESTA SEMANA" in summ["text"]
    for section in ("QUIÉN SOY", "QUÉ DESCUBRIMOS", "OPCIONES PÚBLICAS", "PREGUNTAS PARA CONVERSAR EN CASA"):
        assert section in summ["text"]
    assert "Me gusta crear cosas desde cero." in summ["text"]  # el reporte habla en primera persona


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
    said = {bot.disc._short(a, 90) for a in SOFIA}
    assert all(e["frase"] in said and e["senales"] for e in top["evidencia"])
    assert top["senales"] == len({x for e in top["evidencia"] for x in e["senales"]})


def test_discovery_before_careers_with_evidence_and_moments(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = explore()
    for m in SOFIA:
        r = turn(st, ctx, message=m)
        st = r["state"]
        if st["phase"] != "explore":
            break
    assert st["phase"] == "discover"
    assert not any(m.get("payload", {}).get("type") == "recommendations" for m in r["messages"])
    data = _payload(r, "discovery")
    textos = [d["texto"] for d in data["descubrimientos"]]
    assert "Te gusta crear cosas desde cero." in textos
    assert "Aprendes mejor haciendo que leyendo." in textos
    assert all(d["frase"] for d in data["descubrimientos"] if d["tipo"] != "preocupacion")
    assert data["momentos"][0]["titulo"].startswith("Cuando diseñé el afiche")  # las historias primero


def test_rejecting_a_discovery_removes_it_from_profile(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = at("discover", answers={"t1": {"text": "organizo al grupo", "areas": ["negocios"], "keywords": ["organiz"],
                                        "fortalezas": ["organización", "liderazgo"]}})
    bot.recompute_profile(st)
    r = turn(st, ctx, action="reject_discovery", value="f:liderazgo")
    assert r["state"]["profile"]["fortalezas"] == ["organización"]
    assert all(d["id"] != "f:liderazgo" for d in _payload(r, "discovery")["descubrimientos"])


def test_influences_detector(carreras, cfg):
    st = at("results", answers={
        "t1": {"text": "me encanta dibujar y quiero crear cosas"},
        "t2": {"text": "mis papás quieren que estudie medicina y mi familia piensa que el arte no da plata"}})
    st["profile"]["preocupaciones"] = ["presion_familiar"]
    st["profile"]["valores"] = ["creatividad"]
    infl = bot.disc.influences(st)
    assert sum(infl["reparto"].values()) == 100
    assert infl["reparto"]["familia"] > 0 and infl["reparto"]["tu_voz"] > 0
    assert infl["aparece"] == ["presión familiar"] and infl["valoras"] == ["creatividad"]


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

    guia = _payload(turn(r["state"], ctx, action="share"), "family_summary")["text"]  # ya no pregunta presupuesto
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


def test_budget_is_asked_in_family_act_and_checks_favorite(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    r = turn(r["state"], ctx, action="favorite", value="T1")  # Diseño Gráfico desde S/ 600
    r = turn(r["state"], ctx, action="fav_skip")
    r = turn(r["state"], ctx, action="share")
    assert r["state"]["phase"] == "ask_budget"
    r = turn(r["state"], ctx, action="budget", value=500)
    assert r["state"]["phase"] == "share" and "más de lo que pueden invertir" in r["messages"][0]["text"]
    assert turn(r["state"], ctx, action="share")["state"]["phase"] == "share"  # no vuelve a preguntar


def test_discovery_hides_concerns_and_adds_voice(carreras, cfg):
    ctx = make_ctx(carreras, cfg)
    st = at("discover", answers={
        "t1": {"text": "me encanta dibujar", "areas": ["arte_diseno"], "keywords": ["dibuj"],
               "fortalezas": ["comunicación visual"]},
        "t2": {"text": "mis papás quieren que estudie medicina y mi familia dice que el arte no da plata"}})
    bot.recompute_profile(st)
    st["profile"]["preocupaciones"] = ["presion_familiar"]
    data = _payload(turn(st, ctx, action="show_discovery"), "discovery")
    assert all(d["tipo"] != "preocupacion" for d in data["descubrimientos"])
    assert data["voz"] and "familia" in data["voz"]

# ---------------------------------------------------------------- mejoras UX (análisis integral)

def test_m1_name_and_age_in_one_welcome_message(carreras, cfg):
    """M1: «Soy Ana de 16 años» en ask_name captura nombre Y edad sin dos turnos separados."""
    ctx = make_ctx(carreras, cfg)
    r = turn(None, ctx, action="init")
    r = turn(r["state"], ctx, action="start")
    assert r["state"]["phase"] == "ask_name"
    # Un mensaje con nombre + edad → debe saltar directo a ask_stage
    r = turn(r["state"], ctx, message="Soy Ana de 16 años")
    assert r["state"]["name"] == "Ana", f"nombre: {r['state']['name']!r}"
    assert r["state"]["age"] == 16, f"edad: {r['state']['age']!r}"
    assert r["state"]["phase"] == "ask_stage", f"fase: {r['state']['phase']!r}"
    # Sin edad en el mensaje → sigue flujo normal de dos pasos
    r2 = turn(None, ctx, action="init")
    r2 = turn(r2["state"], ctx, action="start")
    r2 = turn(r2["state"], ctx, message="Soy Rodrigo")
    assert r2["state"]["name"] == "Rodrigo"
    assert r2["state"]["phase"] == "ask_age"


def test_m2_deepen_references_accumulated_history(carreras, cfg):
    """M2: en fallback la pregunta de profundización menciona palabras acumuladas del historial, no solo la última."""
    ctx = make_ctx(carreras, cfg)
    # Primer turno: habla de dibujar → queda «dibujar» en el perfil
    r = turn(explore(), ctx, message="me gusta dibujar personajes animados")
    # Segundo turno: habla de código → el deepen de tecnología debería mencionar «dibujar» O «personajes» del historial
    r2 = turn(r["state"], ctx, message="también me gusta programar juegos en mi computadora")
    q_text = r2["state"].get("current_q", {}).get("text", "")
    # El deepen puede profundizar en arte (primer área) o tecnología (segundo área)
    # En cualquier caso, debe referenciar alguna palabra del perfil acumulado
    profile_words = r2["state"]["profile"].get("palabras") or []
    assert profile_words, "El perfil debe tener palabras acumuladas"
    # Si hay una pregunta de profundización, debe contener una palabra del historial
    if "deepen:" in (r2["state"].get("current_q") or {}).get("id", ""):
        assert any(w.lower() in q_text.lower() for w in profile_words[:3]), (
            f"Pregunta '{q_text}' no referencia ninguna de las palabras del perfil {profile_words[:3]}")


def test_r2_family_intro_text_explains_optionality(carreras, cfg):
    """R2: el texto del acto familiar explica que es opcional y qué se comparte."""
    from pathfinder.payloads import family_options
    st = bot.new_state()
    msgs = family_options(st)
    text = msgs[0]["text"]
    assert "opcional" in text.lower(), "debe decir que es opcional"
    assert "compartir" in text.lower() or "comparte" in text.lower(), "debe mencionar qué se comparte"
    buttons = [b["label"] for b in msgs[0]["buttons"]]
    assert any("volver" in b.lower() or "ahora no" in b.lower() for b in buttons), (
        "debe haber un botón de salida claro")


def test_f2_family_button_in_rec_cards_no_separate_message(carreras, cfg):
    """F2: el botón de familia está en los botones del mensaje de rec-cards (no en un mensaje intrusivo separado).
    La invitación familiar no debe generar un segundo mensaje de texto que interrumpa el paso 4."""
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    # El mensaje de rec-cards tiene el botón de familia en sus botones
    rec_msg = next(m for m in r["messages"] if m.get("payload", {}).get("type") == "recommendations")
    labels = [b["label"].lower() for b in (rec_msg.get("buttons") or [])]
    assert any("familia" in l or "familiar" in l for l in labels), (
        f"El botón de familia debe estar en los botones de rec-cards: {labels}")
    # No debe haber un segundo mensaje de texto cuyo único contenido sea invitar a la familia
    text_msgs = [m for m in r["messages"] if m.get("text") and not m.get("payload")]
    for m in text_msgs:
        # ningún mensaje de texto puro debe hablar de familia en el paso 4 sin acción del estudiante
        t = m["text"].lower()
        assert not (("familia" in t or "casa" in t) and "opcional" in t), (
            f"No debe haber mensaje intrusivo de familia en paso 4: {m['text']!r}")


def test_m5_favorite_message_clarifies_no_decision(carreras, cfg):
    """M5: el texto al marcar favorita aclara que no es una decisión definitiva."""
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    recs = r["state"]["recommendations"]
    r2 = turn(r["state"], ctx, action="favorite", value=recs[0]["id"])
    text = r2["messages"][0]["text"]
    assert "no significa" in text.lower() or "no es" in text.lower() or "no implica" in text.lower() or \
           "no la elegiste" in text.lower() or "no quiere decir" in text.lower(), (
        f"El mensaje de favorita debe aclarar que no es una decisión: {text!r}")


# ---------------------------------------------------------------- C1: cierre inequívoco tras paso familiar

def _sofia_to_share(carreras, cfg):
    """Lleva a Sofía hasta la guía familiar completa, pasando por el flujo de presupuesto."""
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    recs = r["state"]["recommendations"]
    r = turn(r["state"], ctx, action="favorite", value=recs[0]["id"])
    r = turn(r["state"], ctx, action="fav_skip")  # por qué favorita: saltar → phase=share
    # action="share" puede activar ask_budget si aún no se preguntó el presupuesto
    r = turn(r["state"], ctx, action="share")
    if r["state"]["phase"] == "ask_budget":
        r = turn(r["state"], ctx, action="budget", value=None)  # presupuesto: prefiero no decir
    # ahora sí phase == "share" con budget_asked=True → ask(share) produce la guía + closing_card
    if r["state"]["phase"] == "share":
        r = turn(r["state"], ctx, action="share")
    return r


def test_c1_share_route_ends_with_closing_card(carreras, cfg):
    """C1: la ruta de guía familiar debe terminar con closing_card, sin botón «Empezar de nuevo» al mismo nivel."""
    r = _sofia_to_share(carreras, cfg)
    payloads = [m.get("payload", {}).get("type") for m in r["messages"]]
    assert "closing_card" in payloads, f"Debe haber un closing_card al final: {payloads}"
    cc = next(m for m in r["messages"] if m.get("payload", {}).get("type") == "closing_card")
    assert cc["payload"]["data"]["resumen"]
    assert "familia" in cc["payload"]["data"]["resumen"].lower() or "opciones" in cc["payload"]["data"]["resumen"].lower()


def test_c1_sobremesa_route_ends_with_closing_card(carreras, cfg):
    """C1: la ruta modo sobremesa también debe terminar con closing_card."""
    ctx = make_ctx(carreras, cfg)
    r = run_sofia(ctx)
    r2 = turn(r["state"], ctx, action="family_prep")
    r3 = turn(r2["state"], ctx, action="sobremesa")
    r4 = turn(r3["state"], ctx, action="sobremesa_result",
              value={"quien": "Mamá", "preocupaciones": [], "presupuesto": None})
    payloads = [m.get("payload", {}).get("type") for m in r4["messages"]]
    assert "closing_card" in payloads, f"La sobremesa debe terminar con closing_card: {payloads}"


def test_c1_closing_card_has_no_restart_as_top_button(carreras, cfg):
    """C1: «Empezar de nuevo» solo vive dentro de closing_card, nunca como botón de nivel superior."""
    r = _sofia_to_share(carreras, cfg)
    top_buttons = [b["label"] for m in r["messages"] for b in (m.get("buttons") or [])]
    assert "Empezar de nuevo" not in top_buttons, (
        f"«Empezar de nuevo» no debe ser un botón de nivel superior: {top_buttons}")
