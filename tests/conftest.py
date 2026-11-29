import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "backend"))

SAMPLE_CSV = """id,nombre,tipo,area,duracion_anios,pension_mensual_min_soles_ref,pension_mensual_max_soles_ref,intereses_relacionados,salidas_laborales,opcion_publica
T1,Diseño Gráfico,Carrera universitaria,Arte y diseño,5,600,2300,diseño; arte; creatividad; dibujo,Diseñador de marca; Ilustrador,No
T2,Desarrollo Web,Programa técnico,Tecnología,3,350,900,programación; web; tecnología; diseño,Desarrollador web; Diseñador UI,No
T3,Enfermería,Carrera universitaria,Salud,5,0,1800,salud; cuidar; ayudar,Enfermero/a; Promotor de salud,Sí
T4,Marketing Digital,Programa técnico,Negocios,3,400,1200,marketing; redes sociales; publicidad,Community manager; Analista digital,No
T5,Contabilidad,Programa técnico,Negocios,3,300,800,números; contabilidad; finanzas,Asistente contable,Sí
"""


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    return tmp_path


@pytest.fixture
def carreras():
    import csv_loader
    return csv_loader.parse_csv(SAMPLE_CSV, "carreras")["rows"]


@pytest.fixture
def cfg():
    from schema import config_defaults
    return config_defaults()
