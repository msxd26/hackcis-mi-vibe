"""Agente Gemini (LangChain) con modelos falsos: sin red ni API key real."""
import re
import time

import pytest

import llm
from pathfinder import router
from pathfinder.agent import model
from pathfinder.agent.schemas import Camino, Senales, Turno

PRIMARY, BACKUP = "gemini-3.8-flash", "gemini-flash-lite-latest"


class FakeGemini:
    """Sustituye a ChatGoogleGenerativeAI: `behaviors[modelo]` decide qué responde cada modelo."""

    def __init__(self):
        self.behaviors, self.calls, self.sent = {}, [], []

    def factory(self, name, api_key):
        fake = self

        class Runnable:
            def __init__(self, structured):
                self.structured = structured

            def with_structured_output(self, schema, method=None):
                return Runnable(True)

            def invoke(self, messages):
                fake.calls.append(name)
                fake.sent.append(messages)
                behavior = fake.behaviors.get(name)
                if behavior is None:
                    raise RuntimeError("503 UNAVAILABLE")
                return behavior(messages) if callable(behavior) else behavior

        return Runnable(False)


@pytest.fixture
def gemini(monkeypatch):
    g = FakeGemini()
    monkeypatch.setattr(model, "_chat", g.factory)
    return g


@pytest.fixture
def ctx(carreras, cfg):
    cfg.update(llm_enabled="Sí", gemini_api_key="fake-test-key", gemini_model=PRIMARY, gemini_model_respaldo=BACKUP)
    return {"cfg": cfg, "carreras": carreras, "perfiles": []}


def talk(state, ctx, **kw):
    return router.handle(state, ctx=ctx, **kw)


def to_explore(ctx, etapa="escolar"):
    r = talk(None, ctx, action="init")
    for kw in (dict(action="start"), dict(message="Me llamo Ana"), dict(message="16"),
               dict(action="stage", value=etapa)):
        r = talk(r["state"], ctx, **kw)
    assert r["state"]["phase"] == "explore"
    return r


def turno(mensaje="¡Qué bacán que dibujes! Cuéntame la última vez que creaste algo que te enorgulleció.",
          accion="conversar", caminos=(), **senales):
    return Turno(mensaje=mensaje, accion=accion, caminos=list(caminos),
                 senales=Senales(**({"areas": ["arte_diseno"], "fortalezas": ["creatividad"], "palabras": ["dibujar"]}
                                    | senales)))


def test_name_age_and_stage_never_call_gemini(gemini, ctx):
    to_explore(ctx)
    assert gemini.calls == []


def test_valid_turn_is_interpreted_by_gemini(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="me encanta dibujar personajes")
    assert r["modo"] == "ia" and r["modelo"] == PRIMARY and "aviso" not in r
    m = r["messages"][-1]
    assert m["ia"] and m["text"].startswith("¡Qué bacán")
    ans = r["state"]["answers"]["t1"]
    assert "arte_diseno" in ans["areas"] and "creatividad" in ans["fortalezas"] and ans["ia"]
    assert r["state"]["chat"][-2:] == [{"r": "u", "t": "me encanta dibujar personajes"},
                                       {"r": "a", "t": m["text"]}]
    assert llm.LAST["ok"] is True and llm.LAST["modelo"] == PRIMARY


def test_name_and_age_are_never_sent(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    talk(to_explore(ctx)["state"], ctx, message="Soy Ana, tengo 16 y me gusta dibujar")
    sent = " ".join(str(content) for _, content in gemini.sent[0])
    assert not re.search(r"\bAna\b", sent) and "[nombre]" in sent
    assert '"edad"' not in sent and "16 años" not in sent


def test_stage_reaches_the_prompt(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    talk(to_explore(ctx, etapa="egresado")["state"], ctx, message="trabajo en una tienda y me gusta vender")
    assert "ya terminó el colegio" in gemini.sent[0][-1][1]


def test_recommend_only_catalog_ids_with_gemini_reasons(gemini, ctx):
    r = to_explore(ctx)
    gemini.behaviors[PRIMARY] = turno()
    r = talk(r["state"], ctx, message="me gusta dibujar y crear cosas en la computadora")
    gemini.behaviors[PRIMARY] = turno(
        "Estos caminos encajan con lo que eres:", accion="conversar",  # el evento obliga a recomendar
        caminos=[Camino(id="C99", afinidad="alta", porque="Inventado: no existe en el catálogo."),
                 Camino(id="t1", afinidad="alta", porque="Mencionaste que te encanta dibujar; en Diseño Gráfico eso es el día a día.")])
    r = talk(r["state"], ctx, action="confirm_profile")
    recs = next(m["payload"]["data"] for m in r["messages"] if m.get("payload", {}).get("type") == "recommendations")
    ids = [x["id"] for x in recs]
    assert ids[0] == "T1" and "C99" not in ids and len(ids) >= 3  # se completa hasta 3 con el motor
    assert recs[0]["porque_ia"] and recs[0]["porque"].startswith("Mencionaste") and recs[0]["compatibilidad"] == "alta"
    assert r["state"]["phase"] == "results" and r["modo"] == "ia"


def test_finish_explore_event_shows_discovery(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="cuando organicé el campeonato del colegio, coordiné a todos")
    gemini.behaviors[PRIMARY] = turno("Veo a alguien creativo que organiza a los demás.", accion="recomendar")
    r = talk(r["state"], ctx, action="finish_explore")
    assert r["state"]["phase"] == "discover"
    assert any(m.get("payload", {}).get("type") == "discovery" for m in r["messages"])
    assert r["messages"][0]["text"].startswith("Veo a alguien") and r["messages"][0]["ia"]


def test_detail_action_uses_catalog_data(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno("Mira cómo sería Diseño Gráfico:", accion="detalle",
                                      caminos=[Camino(id="T1", afinidad="alta", porque="Por tu gusto por dibujar.")])
    st = to_explore(ctx)["state"]
    st["phase"] = "results"
    r = talk(st, ctx, message="¿cómo es diseño gráfico?")
    details = next(m["payload"]["data"] for m in r["messages"] if m.get("payload", {}).get("type") == "details")
    assert details["id"] == "T1" and details["nombre"] == "Diseño Gráfico"


def test_backup_model_answers_when_primary_fails(gemini, ctx):
    gemini.behaviors[BACKUP] = turno()  # el principal no tiene comportamiento → 503
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar")
    assert r["modo"] == "ia" and r["modelo"] == BACKUP and gemini.calls == [PRIMARY, BACKUP]
    assert llm.LAST["ok"] is True and llm.LAST["modelo"] == BACKUP


def test_all_models_fail_rules_continue_on_same_state(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar")
    before = dict(r["state"]["answers"])
    gemini.behaviors.clear()  # ahora todo falla
    r = talk(r["state"], ctx, message="diseñar logos y páginas web")
    assert r["modo"] == "reglas" and "progreso está a salvo" in r["aviso"]
    assert set(before) <= set(r["state"]["answers"]) and len(r["state"]["answers"]) == 2  # nada se perdió
    assert r["state"]["phase"] == "explore" and r["messages"][-1]["text"].endswith("?")
    assert not any(m.get("ia") for m in r["messages"])
    assert llm.LAST["ok"] is False and "503" in llm.LAST["detalle"]


@pytest.mark.parametrize("bad", [None, Turno(mensaje="   ", accion="conversar")])
def test_empty_or_invalid_output_falls_back(gemini, ctx, bad):
    gemini.behaviors[PRIMARY] = bad
    gemini.behaviors[BACKUP] = bad
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar")
    assert r["modo"] == "reglas" and r["messages"]


def test_turn_never_exceeds_budget(gemini, ctx, monkeypatch):
    monkeypatch.setattr(model, "TURN_BUDGET", 0.6)
    monkeypatch.setattr(model, "MIN_ATTEMPT_TIME", 0.1)
    gemini.behaviors[PRIMARY] = lambda _: time.sleep(2) or turno()
    st = to_explore(ctx)["state"]
    t = time.monotonic()
    r = talk(st, ctx, message="me gusta dibujar")
    assert time.monotonic() - t < 1.5 and r["modo"] == "reglas"
    assert "tardó" in llm.LAST["detalle"]


def test_mechanical_buttons_do_not_call_gemini(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar y diseñar")
    r = talk(r["state"], ctx, action="show_results")  # evento → agente (recomienda)
    calls = len(gemini.calls)
    r = talk(r["state"], ctx, action="details", value="T1")
    r = talk(r["state"], ctx, action="compare")
    assert len(gemini.calls) == calls and r["modo"] == "ia"


def test_ai_disabled_uses_rules_without_notice(gemini, ctx):
    ctx["cfg"]["llm_enabled"] = "No"
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar")
    assert gemini.calls == [] and r["modo"] == "reglas" and "aviso" not in r


def test_chat_history_is_trimmed(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = to_explore(ctx)
    for i in range(10):
        r = talk(r["state"], ctx, message=f"me gusta dibujar {i}")
    assert len(r["state"]["chat"]) <= router.CHAT_KEEP


def test_old_saved_state_without_new_fields_still_works(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    st = to_explore(ctx)["state"]
    del st["chat"], st["etapa"]
    r = talk(st, ctx, message="me gusta dibujar")
    assert r["modo"] == "ia" and r["state"]["chat"]


@pytest.mark.parametrize("name,expected", [("gemini-3.8-flash", {"thinking_level": "low"}),
                                           ("gemini-2.5-flash", {"thinking_budget": 0}),
                                           ("gemini-flash-lite-latest", {})])
def test_low_thinking_for_reasoning_models(name, expected):
    assert model.thinking_kwargs(name) == expected


def test_slow_primary_is_hedged_with_backup(gemini, ctx, monkeypatch):
    monkeypatch.setattr(model, "HEDGE_AFTER", 0.2)
    monkeypatch.setattr(model, "CALL_TIMEOUT", 0.6)
    gemini.behaviors[PRIMARY] = lambda _: time.sleep(2) or turno("lento")
    gemini.behaviors[BACKUP] = turno("rápido")
    st = to_explore(ctx)["state"]
    t = time.monotonic()
    r = talk(st, ctx, message="me gusta dibujar")
    assert r["modelo"] == BACKUP and r["messages"][-1]["text"] == "rápido" and time.monotonic() - t < 1.0


def test_primary_is_preferred_when_it_arrives_in_time(gemini, ctx, monkeypatch):
    monkeypatch.setattr(model, "HEDGE_AFTER", 0.1)
    monkeypatch.setattr(model, "CALL_TIMEOUT", 1.0)
    gemini.behaviors[PRIMARY] = lambda _: time.sleep(0.4) or turno("principal")
    gemini.behaviors[BACKUP] = turno("respaldo")
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar")
    assert r["modelo"] == PRIMARY and r["messages"][-1]["text"] == "principal"
    assert gemini.calls == [PRIMARY, BACKUP]  # el respaldo se lanzó, pero manda el principal


def test_questions_after_results_do_not_pollute_profile(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar")
    r = talk(r["state"], ctx, action="show_results")
    answers = dict(r["state"]["answers"])
    gemini.behaviors[PRIMARY] = Turno(mensaje="Dura 3 años.", accion="conversar",
                                      senales=Senales(palabras=["cuánto dura", "el primero"]))
    r = talk(r["state"], ctx, message="¿cuánto dura el primero?")
    assert r["state"]["answers"] == answers and "cuánto dura" not in r["state"]["profile"]["palabras"]


def test_gemini_reading_wins_over_keyword_guesses(gemini, ctx):
    """«La dueña se enfermó» dispara «salud» por palabras clave; Gemini entiende que es otra cosa."""
    gemini.behaviors[PRIMARY] = turno(areas=["negocios"], fortalezas=["liderazgo"], palabras=["pedidos a proveedores"])
    r = talk(to_explore(ctx, etapa="egresado")["state"], ctx,
             message="la dueña se enfermó y yo me encargué sola de la tienda e hice los pedidos")
    assert r["state"]["profile"]["areas"] == ["negocios"] and "salud" not in r["state"]["profile"]["areas"]


# ---------------------------------------------------------------- navegación de opciones (UI)

def _recs_of(r):
    return next(m["payload"]["data"] for m in r["messages"] if m.get("payload", {}).get("type") == "recommendations")


def _recommended(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar y crear cosas en la computadora")
    gemini.behaviors[PRIMARY] = turno("Mira estas opciones:", caminos=[
        Camino(id="T1", afinidad="alta", porque="Dijiste que te encanta dibujar; en Diseño Gráfico eso es lo central.")])
    return talk(r["state"], ctx, action="confirm_profile")


def test_back_to_options_shows_the_same_options_without_calling_gemini(gemini, ctx):
    r = _recommended(gemini, ctx)
    before = _recs_of(r)
    r = talk(r["state"], ctx, action="details", value=before[1]["id"])
    calls = len(gemini.calls)
    r = talk(r["state"], ctx, action="back_to_options")
    after = _recs_of(r)
    assert len(gemini.calls) == calls  # volver no recalcula ni cambia la lista
    assert [x["id"] for x in after] == [x["id"] for x in before]
    assert [x["compatibilidad"] for x in after] == [x["compatibilidad"] for x in before]
    assert after[0]["porque"] == before[0]["porque"] and after[0]["porque_ia"]


def test_details_separate_catalog_data_from_interpretation(gemini, ctx):
    r = _recommended(gemini, ctx)
    r = talk(r["state"], ctx, action="details", value="T1")
    d = next(m["payload"]["data"] for m in r["messages"] if m.get("payload", {}).get("type") == "details")
    assert d["encaje"]["porque"].startswith("Dijiste") and d["encaje"]["porque_ia"]
    assert d["siguientes_pasos"] and all(isinstance(x, str) and x for x in d["siguientes_pasos"])
    assert "becas" in d["faltan"]  # el catálogo no trae becas: se dice, no se inventa
    labels = [b["label"] for m in r["messages"] for b in m.get("buttons") or []]
    assert "Volver a mis opciones" in labels and not any("vida" in x.lower() for x in labels)


def test_public_option_without_pension_is_explained(carreras):
    from pathfinder.payloads import details_payload
    c = next(c for c in carreras if c.get("pension_mensual_min_soles_ref") == 0)
    d = details_payload(c, carreras)["data"]
    assert d["pension_min"] == 0 and "otros gastos" in d["costo"]["explicacion"]


def test_shows_the_products_number_of_options_even_if_gemini_proposes_more(gemini, ctx):
    gemini.behaviors[PRIMARY] = turno()
    r = talk(to_explore(ctx)["state"], ctx, message="me gusta dibujar y crear cosas en la computadora")
    ids = [c["id"] for c in ctx["carreras"][:5]]
    gemini.behaviors[PRIMARY] = turno("Mira estas opciones:", caminos=[
        Camino(id=i, afinidad="media", porque="Dijiste que te gusta crear cosas en la computadora.") for i in ids])
    r = talk(r["state"], ctx, action="confirm_profile")
    assert [x["id"] for x in _recs_of(r)] == ids[:3] and len(r["state"]["recommendations"]) == 3


def test_ambiguous_labels_are_gone_from_the_app():
    """«Ya muéstrame lo que descubriste» y «Cómo sería mi vida aquí» no deben volver a aparecer."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    files = [*root.joinpath("backend").glob("**/*.py"), *root.joinpath("frontend", "src").glob("**/*.ts")]
    banned = re.compile(r"mu[eé]strame lo que descubriste|c[oó]mo ser[ií]a (mi|tu) vida", re.IGNORECASE)
    hits = [str(f.relative_to(root)) for f in files
            if ".venv" not in f.parts and "tests" not in f.parts and banned.search(f.read_text(encoding="utf-8"))]
    assert hits == []


# ---------------------------------------------------------------- consistencia de navegación en results (UI)

def test_results_conversation_offers_back_to_profile_button(gemini, ctx):
    """En la fase results, el agente debe ofrecer «Volver a mis opciones»; el botón ← Atrás del encabezado
    cubre la navegación hacia el perfil — no es necesario duplicarlo en los botones del chat."""
    gemini.behaviors[PRIMARY] = turno()
    r = _recommended(gemini, ctx)
    # El primer mensaje tiene las rec-cards; el bot responde una pregunta libre sobre las opciones
    gemini.behaviors[PRIMARY] = Turno(mensaje="Claro, te explico más sobre Diseño Gráfico.",
                                      accion="conversar")
    r = talk(r["state"], ctx, message="¿qué tal Diseño Gráfico?")
    assert r["state"]["phase"] == "results"
    buttons = [b["label"] for m in r["messages"] for b in (m.get("buttons") or [])]
    assert "Volver a mis opciones" in buttons
    # F3: «Volver al resumen de mi perfil» se eliminó del chat en results (← Atrás lo cubre)
    assert "Volver al resumen de mi perfil" not in buttons


def test_redirect_message_is_clear_and_safe_for_adolescents(ctx, monkeypatch):
    """La redirección fuera de alcance debe ser amable, breve y no contener jerga técnica."""
    from pathfinder.agent import guard as g
    for text in (g.REDIRECT, g.MANIPULATION):
        assert len(text) < 300, "El mensaje de redirección es demasiado largo para un adolescente"
        assert "PathFinder" in text or "hacer" in text, "Debe mencionar qué sí puede hacer"
        assert "prompt" not in text.lower() and "api" not in text.lower(), "No debe exponer jerga técnica"
        assert "¿" in text, "Debe terminar con una pregunta que invite a continuar"
