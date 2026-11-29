"""Persistencia en archivos JSON dentro de DATA_DIR.

Solo guarda datos de catálogo (carreras, perfiles) y configuración. Los datos
personales del estudiante NUNCA se guardan en el servidor (Restricción 6): viajan
en el estado de la sesión que vive en el navegador.
"""
import json
import os
import threading
from pathlib import Path

from schema import config_defaults

_lock = threading.Lock()


def data_dir():
    d = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _read(name, default):
    path = data_dir() / f"{name}.json"
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _write(name, value):
    path = data_dir() / f"{name}.json"
    tmp = path.with_suffix(".tmp")
    with _lock:
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(value, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)


def get_carreras():
    return _read("carreras", [])


def save_carreras(rows):
    _write("carreras", rows)


def get_perfiles():
    return _read("perfiles", [])


def save_perfiles(rows):
    _write("perfiles", rows)


def get_config():
    cfg = config_defaults()
    cfg.update(_read("config", {}))
    return cfg


def save_config(values):
    current = _read("config", {})
    current.update(values)
    _write("config", current)
    return get_config()


def get_rows(kind):
    return get_carreras() if kind == "carreras" else get_perfiles()


def save_rows(kind, rows):
    (save_carreras if kind == "carreras" else save_perfiles)(rows)
