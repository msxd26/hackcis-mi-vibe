"""Gemini simulado con un servidor HTTP local (sin red ni API key real)."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import chatbot_engine as bot
import llm


class FakeGemini:
    def __init__(self):
        self.delay, self.text, self.status, self.calls = 0.0, "{}", 200, 0
        fake = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                fake.calls += 1
                time.sleep(fake.delay)
                body = json.dumps({"candidates": [{"content": {"parts": [{"text": fake.text}]}}]}).encode()
                try:
                    self.send_response(fake.status)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass  # el cliente ya cortó por timeout

            def log_message(self, *a):
                pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


@pytest.fixture
def gemini(monkeypatch):
    g = FakeGemini()
    monkeypatch.setattr(llm, "URL", f"http://127.0.0.1:{g.srv.server_port}/{{model}}")
    yield g
    g.srv.shutdown()


@pytest.fixture
def ia_cfg(cfg):
    cfg.update(llm_enabled="Sí", gemini_api_key="fake-test-key", gemini_model="gemini-test")
    return cfg


def to_explore(ctx):
    r = bot.handle(None, action="init", ctx=ctx)
    for kw in (dict(action="start"), dict(message="Me llamo Ana"), dict(message="16")):
        r = bot.handle(r["state"], ctx=ctx, **kw)
    assert r["state"]["phase"] == "explore"
    return r


def answer(r, ctx, text="me gusta dibujar y crear cosas en la computadora"):
    with llm.turn_budget():
        t = time.monotonic()
        out = bot.handle(r["state"], ctx=ctx, message=text)
        return out, time.monotonic() - t


def test_valid_gemini_response_is_used(gemini, ia_cfg, carreras):
    gemini.text = json.dumps({"areas": [], "keywords": ["dibujar"], "fortalezas": [], "valores": [],
                              "momento": "", "no_sabe": False})
    ctx = {"cfg": ia_cfg, "carreras": carreras, "perfiles": []}
    r, _ = answer(to_explore(ctx), ctx)
    assert gemini.calls >= 1 and r["state"]["answers"]  # interpretó la respuesta y siguió
    assert llm.LAST["ok"] is True


def test_disabled_never_calls_gemini(gemini, cfg, carreras):
    ctx = {"cfg": cfg, "carreras": carreras, "perfiles": []}
    r, _ = answer(to_explore(ctx), ctx)
    assert gemini.calls == 0 and r["messages"]


def test_slow_gemini_turn_fits_frontend_timeout(gemini, ia_cfg, carreras, monkeypatch):
    """Causa raíz: 2 llamadas seguidas (interpretar + elegir pregunta) sumaban más que los 20 s del frontend."""
    monkeypatch.setattr(llm, "CALL_TIMEOUT", 0.6)
    monkeypatch.setattr(llm, "TURN_BUDGET", 1.0)
    monkeypatch.setattr(llm, "MIN_CALL_TIME", 0.2)
    gemini.delay = 3
    ctx = {"cfg": ia_cfg, "carreras": carreras, "perfiles": []}
    r = to_explore(ctx)
    with llm.turn_budget(1.0):
        t = time.monotonic()
        r2 = bot.handle(r["state"], ctx=ctx, message="me gusta dibujar y crear cosas en la computadora")
        took = time.monotonic() - t
    assert took < 1.5 and gemini.calls == 1  # tras vencer una llamada, no espera la segunda
    assert r2["state"]["phase"] == "explore" and r2["messages"][-1]["text"].endswith("?")  # siguió con reglas
    assert "tardó" in llm.LAST["detalle"]
    r3 = bot.handle(r2["state"], ctx={**ctx, "cfg": {**ia_cfg, "llm_enabled": "No"}}, message="diseñar logos")
    assert r3["state"]["turn"] == r2["state"]["turn"] + 1  # puede continuar al siguiente paso


def test_budget_caps_total_time_across_calls(gemini, ia_cfg, monkeypatch):
    monkeypatch.setattr(llm, "MIN_CALL_TIME", 0.2)
    gemini.delay = 0.5
    with llm.turn_budget(0.8):
        t = time.monotonic()
        assert llm._call(ia_cfg, "x", want_json=False) is not None
        assert llm._call(ia_cfg, "x", want_json=False) is None  # quedaban ~0.3 s: corta a tiempo
        assert llm._call(ia_cfg, "x", want_json=False) is None  # presupuesto agotado: ni lo intenta
        assert time.monotonic() - t < 1.2
    assert gemini.calls == 2


@pytest.mark.parametrize("text", ["no es json", json.dumps({"areas": None, "keywords": "dibujo"}),
                                  json.dumps(["lista"])])
def test_invalid_gemini_response_falls_back(gemini, ia_cfg, carreras, text):
    gemini.text = text
    ctx = {"cfg": ia_cfg, "carreras": carreras, "perfiles": []}
    r, _ = answer(to_explore(ctx), ctx)
    assert r["state"]["phase"] == "explore" and r["messages"][-1]["text"].endswith("?")


def test_provider_error_falls_back(gemini, ia_cfg, carreras):
    gemini.status = 429
    ctx = {"cfg": ia_cfg, "carreras": carreras, "perfiles": []}
    r, _ = answer(to_explore(ctx), ctx)
    assert r["messages"] and llm.LAST["ok"] is False and "429" in llm.LAST["detalle"]


def test_api_chat_uses_turn_budget(data_dir, monkeypatch):
    import app as app_module
    seen = []
    monkeypatch.setattr(bot, "handle", lambda *a, **k: seen.append(llm._deadline.get()) or {"ok": True})
    r = app_module.app.test_client().post("/api/chat", json={"action": "init"})
    assert r.status_code == 200 and seen[0] is not None
    assert llm._deadline.get() is None
