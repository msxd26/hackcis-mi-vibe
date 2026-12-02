"""Reconocimiento del nombre al inicio (nombres ficticios; sin llamadas reales a Gemini)."""
import pytest

import chatbot_engine as bot
from pathfinder import router
from pathfinder.agent import model
from pathfinder.agent.schemas import Senales, Turno
from pathfinder.names import parse_name

PRIMARY, BACKUP = "gemini-3.8-flash", "gemini-flash-lite-latest"


@pytest.mark.parametrize("text,name", [
    ("Me llamo Rodrigo", "Rodrigo"), ("Hola, soy Rodrigo", "Rodrigo"), ("Buenas, me llamo Rodrigo", "Rodrigo"),
    ("Mi nombre es Rodrigo Quispe", "Rodrigo Quispe"), ("rodrigo", "Rodrigo"), ("ANA MARÍA", "Ana María"),
    ("josé-luis", "José-Luis"), ("María de los Ángeles", "María de los Ángeles"), ("McKenzie", "McKenzie"),
    ("me llamo Rodrigo y tengo 16", "Rodrigo"), ("Rodrigo, tengo 16", "Rodrigo"),
])
def test_clear_names(text, name):
    assert parse_name(text) == name


@pytest.mark.parametrize("text", ["Hola, tengo una duda", "Hola tengo una duda", "Soy de Arequipa", "Hola",
                                  "soy creativo", "dime qué carreras hay", "x", "no sé", "Rodrigo 16"])
def test_no_guessing(text):
    assert parse_name(text) is None


# ---------------------------------------------------------------- flujo completo, con y sin Gemini

class FakeGemini:
    def __init__(self, mode):
        self.mode, self.sent = mode, []

    def factory(self, name, api_key):
        fake = self

        class R:
            def with_structured_output(self, *a, **k):
                return self

            def invoke(self, messages):
                fake.sent.append(messages)
                if fake.mode == "falla":
                    raise RuntimeError("503 UNAVAILABLE")
                return Turno(mensaje="¡Qué bacán! ¿Qué más te gusta hacer?", accion="conversar",
                             senales=Senales(areas=["arte_diseno"], palabras=["dibujar"]))
        return R()


def _ctx(carreras, cfg, ia):
    cfg.update(llm_enabled="Sí" if ia else "No", gemini_api_key="fake-test-key", gemini_model=PRIMARY,
               gemini_model_respaldo=BACKUP)
    return {"cfg": cfg, "carreras": carreras, "perfiles": []}


def _talk(state, ctx, **kw):
    return router.handle(state, ctx=ctx, **kw)


@pytest.mark.parametrize("mode", ["responde", "falla", "sin_ia"])
def test_same_capture_and_persistence_with_gemini_rules_or_failure(carreras, cfg, monkeypatch, mode):
    g = FakeGemini(mode)
    monkeypatch.setattr(model, "_chat", g.factory)
    ctx = _ctx(carreras, cfg, ia=mode != "sin_ia")
    r = _talk(None, ctx, action="init")
    r = _talk(r["state"], ctx, action="start")
    r = _talk(r["state"], ctx, message="Hola, soy Rodrigo Quispe")
    assert r["state"]["name"] == "Rodrigo Quispe" and r["state"]["phase"] == "ask_age"
    assert r["motor"] == "reglas" and r["motivo"] in ("diseño", "ia_desactivada")  # el nombre nunca va a Gemini
    assert not any(m.get("ia") for m in r["messages"])
    for kw in (dict(message="16"), dict(action="stage", value="escolar"), dict(message="me gusta dibujar")):
        r = _talk(r["state"], ctx, **kw)
    assert r["state"]["name"] == "Rodrigo Quispe"  # se conserva al avanzar
    assert not any("cómo te llamas" in (m.get("text") or "").lower() for m in r["messages"])
    expected = {"responde": ("gemini", None), "falla": ("reglas", "fallback"), "sin_ia": ("reglas", "ia_desactivada")}
    assert (r["motor"], r.get("motivo")) == expected[mode]
    if mode == "falla":
        assert not any(m.get("ia") for m in r["messages"])  # el respaldo no se presenta como Gemini
    sent = " ".join(str(c) for msgs in g.sent for _, c in msgs)
    assert "Rodrigo" not in sent and "Quispe" not in sent


def test_name_given_at_welcome_is_not_asked_again(carreras, cfg):
    ctx = _ctx(carreras, cfg, ia=False)
    r = _talk(None, ctx, action="init")
    r = _talk(r["state"], ctx, message="Hola, me llamo Rodrigo")
    assert r["state"]["name"] == "Rodrigo" and r["state"]["phase"] == "ask_age"
    assert "Rodrigo" in r["messages"][-1]["text"]


def test_name_question_only_when_missing(carreras, cfg):
    ctx = _ctx(carreras, cfg, ia=False)
    r = _talk(None, ctx, action="init")
    assert not any("cómo te llamas" in (m.get("text") or "").lower() for m in r["messages"])
    r = _talk(r["state"], ctx, message="Hola")  # saludo sin nombre: ahora sí se pregunta
    assert r["state"]["phase"] == "ask_name" and "cómo te llamas" in r["messages"][-1]["text"].lower()


@pytest.mark.parametrize("text", ["Hola, tengo una duda", "Soy de Arequipa", "soy creativo"])
def test_ambiguous_input_asks_instead_of_guessing(carreras, cfg, text):
    ctx = _ctx(carreras, cfg, ia=False)
    st = bot.new_state()
    st["phase"] = "ask_name"
    r = _talk(st, ctx, message=text)
    assert r["state"]["name"] is None and r["state"]["phase"] == "ask_name"
    assert "nombre" in r["messages"][-1]["text"].lower() or "llamas" in r["messages"][-1]["text"].lower()


def test_doubt_at_welcome_is_acknowledged_and_name_asked(carreras, cfg):
    ctx = _ctx(carreras, cfg, ia=False)
    r = _talk(None, ctx, action="init")
    r = _talk(r["state"], ctx, message="Hola, tengo una duda")
    assert r["state"]["name"] is None and r["state"]["phase"] == "ask_name"
    assert "duda" in r["messages"][0]["text"]


def test_confirmed_name_is_not_overwritten_by_later_text(carreras, cfg, monkeypatch):
    g = FakeGemini("responde")
    monkeypatch.setattr(model, "_chat", g.factory)
    ctx = _ctx(carreras, cfg, ia=True)
    st = bot.new_state()
    st.update(phase="explore", name="Rodrigo", age=16, etapa="escolar")
    for text in ("soy muy creativo", "Soy de Arequipa", "me llamo la atención el diseño", "Lucía es mi amiga"):
        r = _talk(st, ctx, message=text)
        assert r["state"]["name"] == "Rodrigo"


def test_explicit_name_change_is_handled_locally(carreras, cfg, monkeypatch):
    g = FakeGemini("responde")
    monkeypatch.setattr(model, "_chat", g.factory)
    ctx = _ctx(carreras, cfg, ia=True)
    st = bot.new_state()
    st.update(phase="explore", name="Rodrigo", age=16, etapa="escolar")
    r = _talk(st, ctx, message="mejor llámame Rodri")
    assert r["state"]["name"] == "Rodri" and r["motor"] == "reglas" and g.sent == []  # el nombre nuevo no sale
    r = _talk(r["state"], ctx, message="me gusta dibujar con Rodri y Rodrigo")
    sent = " ".join(str(c) for msgs in g.sent for _, c in msgs)
    assert "Rodri" not in sent


def test_router_log_has_no_personal_data(carreras, cfg, monkeypatch, caplog):
    g = FakeGemini("responde")
    monkeypatch.setattr(model, "_chat", g.factory)
    ctx = _ctx(carreras, cfg, ia=True)
    caplog.set_level("INFO")
    st = bot.new_state()
    st["phase"] = "ask_name"
    r = _talk(st, ctx, message="Me llamo Rodrigo Quispe")
    _talk(r["state"], ctx, message="16")
    logs = caplog.text
    assert "motor=reglas" in logs and "Rodrigo" not in logs and "Quispe" not in logs and "fake-test-key" not in logs
