"""Prueba de conexión de /admin y mensajes de error legibles (modelos falsos, sin red)."""
import time

import pytest

import llm
from pathfinder.agent import model


class Msg:
    def __init__(self, content):
        self.content = content


@pytest.fixture
def ia_cfg(cfg):
    cfg.update(llm_enabled="Sí", gemini_api_key="fake-test-key", gemini_model="gemini-3.8-flash")
    return cfg


def fake_chat(behavior):
    class Chat:
        def invoke(self, messages):
            return behavior()
    return lambda *a: Chat()


def raise_(exc):
    raise exc


def test_connection_ok(ia_cfg, monkeypatch):
    monkeypatch.setattr(model, "_chat", fake_chat(lambda: Msg("listo")))
    res = llm.test_connection(ia_cfg)
    assert res["ok"] is True and res["respuesta"] == "listo" and res["segundos"] is not None


def test_connection_quota_error_is_explained(ia_cfg, monkeypatch):
    monkeypatch.setattr(model, "_chat", fake_chat(lambda: raise_(RuntimeError("429 RESOURCE_EXHAUSTED. quota"))))
    res = llm.test_connection(ia_cfg)
    assert res["ok"] is False and "429" in res["detalle"] and "cuota" in res["detalle"]


def test_connection_timeout_is_finite(ia_cfg, monkeypatch):
    monkeypatch.setattr(model, "CALL_TIMEOUT", 0.4)
    monkeypatch.setattr(model, "MIN_ATTEMPT_TIME", 0.1)
    monkeypatch.setattr(model, "_chat", fake_chat(lambda: time.sleep(2) or Msg("tarde")))
    t = time.monotonic()
    res = llm.test_connection(ia_cfg)
    assert res["ok"] is False and "tardó" in res["detalle"] and time.monotonic() - t < 1.5


def test_connection_invalid_config(ia_cfg):
    assert "Falta" in llm.test_connection({**ia_cfg, "gemini_api_key": ""})["detalle"]
    assert "inválido" in llm.test_connection({**ia_cfg, "gemini_model": "gemini 3"})["detalle"]


def test_connection_warns_when_ai_is_off(ia_cfg, monkeypatch):
    monkeypatch.setattr(model, "_chat", fake_chat(lambda: Msg("listo")))
    assert "aviso" in llm.test_connection({**ia_cfg, "llm_enabled": "No"})


@pytest.mark.parametrize("text,expected", [("404 NOT_FOUND models/x", "no existe"),
                                           ("400 API key not valid. API_KEY_INVALID", "API key"),
                                           ("504 DEADLINE_EXCEEDED", "a tiempo")])
def test_errors_are_readable_and_never_leak_the_key(text, expected):
    msg = llm.explain(RuntimeError(text))
    assert expected in msg and "fake-test-key" not in msg


def test_enabled_requires_key_model_and_switch(cfg):
    assert not llm.enabled(cfg)
    assert llm.enabled({**cfg, "llm_enabled": "Sí", "gemini_api_key": "k", "gemini_model": "m"})
