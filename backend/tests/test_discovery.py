import discovery as disc


def by_id(carreras):
    return {c["id"]: c for c in carreras}


def test_reality_check_mixes_area_guidance_and_loaded_data(carreras):
    rc = disc.reality_check(by_id(carreras)["T1"])  # Diseño Gráfico, 5 años
    assert rc["atractivo"] and rc["desafiante"] and len(rc["preguntas"]) == 2
    assert "Son 5 años de estudio antes de ejercer" in rc["desafiante"]
    assert "feedback" in " ".join(rc["preguntas"])
    assert "Existe opción pública" in disc.reality_check(by_id(carreras)["T3"])["atractivo"]


def test_career_gps_only_uses_loaded_careers(carreras):
    extra = {"id": "T6", "nombre": "Diseño Publicitario", "tipo": "Programa técnico", "area": "Arte y diseño",
             "duracion_anios": 3, "pension_mensual_min_soles_ref": 300, "salidas_laborales": ["Diseñador de marca"]}
    gps = disc.career_gps(by_id(carreras)["T1"], [*carreras, extra])
    assert gps["meta"] == "Diseñador de marca"
    ids = {c["id"] for c in [*carreras, extra]}
    assert all(r["id"] in ids for r in gps["rutas"])
    assert gps["rutas"][0]["pasos"][0] == "Universidad"
    assert gps["rutas"][1]["id"] == "T6" and gps["rutas"][1]["pasos"][0] == "Instituto"
    assert disc.career_gps({"id": "X", "nombre": "Sin datos"}, carreras) is None  # sin salidas no inventa


def test_why_text_quotes_the_student():
    ev = [{"frase": "me gusta dibujar", "senales": ["dibujo", "creatividad"]}]
    t = disc.why_text("Diseño Gráfico", ev)
    assert "“me gusta dibujar”" in t and "Diseño Gráfico" in t and "dibujo y creatividad" in t
    assert "explores" in disc.why_text("Contabilidad", [])


def test_values_learning_and_first_person():
    assert "estabilidad económica" in disc.detect_values("quiero un trabajo estable para ayudar a mi familia")
    assert disc.detect_learning("lo aprendo probando") == ["haciendo"]
    assert disc.first_person("Sueles asumir responsabilidades cuando trabajas en grupo.")== "Suelo asumir responsabilidades cuando trabajo en grupo."


def test_career_life_uses_csv_field_or_area_context():
    from discovery import career_life
    base = {"id": "T1", "nombre": "Diseño Gráfico", "area": "Arte y diseño", "salidas_laborales": ["Ilustrador"]}
    vida = career_life(base)
    assert vida["dia"] and vida["problemas"] and vida["personas"] and vida["trabajos"] == ["Ilustrador"]
    assert career_life({**base, "dia_a_dia": "Diseñas piezas para marcas."})["dia"] == "Diseñas piezas para marcas."
    assert career_life({"id": "X", "nombre": "Algo", "area": "Desconocida"}) is None


def test_accordion_labels_come_from_catalog_not_hardcoded(carreras):
    """Los textos de los acordeones del detalle (gps.meta, reality, vida) deben venir del catálogo,
    no de cadenas fijas en el código. Verifica con múltiples carreras para detectar regresiones."""
    from pathfinder.payloads import details_payload
    for c in carreras:
        d = details_payload(c, carreras)["data"]
        # gps.meta == primera salida laboral del catálogo (es lo que usa el label del acordeón GPS)
        if d["gps"] is not None:
            primera_salida = (c.get("salidas_laborales") or [""])[0]
            assert d["gps"]["meta"] == primera_salida, (
                f"{c['nombre']}: gps.meta='{d['gps']['meta']}' != salida='{primera_salida}'")
            assert d["gps"]["meta"]  # nunca vacío si gps está presente
        # reality siempre presente (no None) mientras haya área reconocida
        if c.get("area"):
            assert d["reality"] is not None
            assert d["reality"]["atractivo"] and d["reality"]["desafiante"]
            assert d["reality"]["nota"]  # la nota aclaratoria nunca se omite
        # vida: si se devuelve, contiene al menos dia o trabajos
        if d["vida"] is not None:
            assert d["vida"]["dia"] or d["vida"]["trabajos"]
