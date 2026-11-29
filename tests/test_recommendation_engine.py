import recommendation_engine as eng

SOFIA = {"areas": ["arte_diseno", "tecnologia"], "keywords": ["disen", "dibuj", "web"],
         "fortalezas": ["creatividad"], "presupuesto": None}


def test_at_least_three_recommendations(carreras, cfg):
    out = eng.generate_recommendations(SOFIA, carreras, cfg)
    assert out["status"] == "ok"
    assert len(out["recommendations"]) >= 3
    assert out["recommendations"][0]["id"] in ("T1", "T2")
    assert {r["compatibilidad"] for r in out["recommendations"]} <= {"alta", "media", "baja"}


def test_only_dataset_careers(carreras, cfg):
    out = eng.generate_recommendations(SOFIA, carreras, cfg)
    valid = {c["id"] for c in carreras}
    assert all(r["id"] in valid for r in out["recommendations"])


def test_budget_filter_min_mode_keeps_diseno(carreras, cfg):
    out = eng.generate_recommendations({**SOFIA, "presupuesto": 1000}, carreras, cfg)
    assert "T1" in [r["id"] for r in out["recommendations"]]  # 600 <= 1000


def test_budget_filter_max_mode(carreras, cfg):
    cfg["budget_filter_mode"] = "max"
    out = eng.generate_recommendations({**SOFIA, "presupuesto": 1000}, carreras, cfg)
    recs = out["recommendations"]
    assert recs[0]["id"] == "T2"
    assert "T1" in out["fuera_de_presupuesto"] or "T1" not in [r["id"] for r in recs]


def test_economic_concern_prioritizes_public(carreras, cfg):
    prof = {"areas": ["salud", "social"], "keywords": ["cuidar", "ayudar"], "fortalezas": [],
            "presupuesto": None, "preocupacion_economica": True}
    out = eng.generate_recommendations(prof, carreras, cfg)
    assert out["recommendations"][0]["id"] == "T3"


def test_insufficient_info(carreras, cfg):
    assert eng.generate_recommendations({"areas": [], "keywords": ["x"]}, carreras, cfg)["status"] == "info_insuficiente"


def test_no_data(cfg):
    assert eng.generate_recommendations(SOFIA, [], cfg)["status"] == "sin_datos"


def test_best_fit_respects_priorities():
    recs = [{"id": "A", "nombre": "A", "pension_min": 100, "pension_max": 200, "duracion_anios": 5, "score": 90},
            {"id": "B", "nombre": "B", "pension_min": 1000, "pension_max": 2000, "duracion_anios": 3, "score": 50}]
    assert eng.best_fit(recs, {"costo": 5, "duracion": 0, "compatibilidad": 0})["mejor"]["id"] == "A"
    assert eng.best_fit(recs, {"costo": 0, "duracion": 5, "compatibilidad": 0})["mejor"]["id"] == "B"
