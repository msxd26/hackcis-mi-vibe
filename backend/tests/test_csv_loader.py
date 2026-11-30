import csv_loader
from conftest import SAMPLE_CSV


def test_parse_valid_csv():
    out = csv_loader.parse_csv(SAMPLE_CSV, "carreras")
    assert len(out["rows"]) == 5
    assert out["errors"] == []
    t1 = out["rows"][0]
    assert t1["pension_mensual_min_soles_ref"] == 600
    assert t1["salidas_laborales"] == ["Diseñador de marca", "Ilustrador"]
    assert t1["examen_admision"] is None  # campo por completar desde /admin


def test_semicolon_delimiter_aliases_and_bom():
    text = ("﻿codigo;carrera;tipo;area;duracion;costo_min;costo_max;columna_rara\n"
            "X1;Cocina;Técnico;Gastronomía;2;200;500;foo\n")
    out = csv_loader.parse_csv(text, "carreras")
    row = out["rows"][0]
    assert row["id"] == "X1" and row["nombre"] == "Cocina"
    assert row["tipo"] == "Programa técnico"
    assert row["extra"] == {"columna_rara": "foo"}
    assert out["unmapped_columns"] == ["columna_rara"]


def test_validation_errors():
    text = ("id,nombre,tipo,area,duracion_anios,pension_mensual_min_soles_ref,pension_mensual_max_soles_ref\n"
            "A,,Otro,X,3,900,100\nA,B,Programa técnico,X,3,1,2\n")
    errs = csv_loader.parse_csv(text, "carreras")["errors"]
    assert errs[0]["fila"] == 2
    assert any("Nombre" in e for e in errs[0]["errores"])
    assert any("mínima es mayor" in e for e in errs[0]["errores"])
    assert any("duplicado" in e for e in errs[1]["errores"])


def test_real_format_aliases_and_derivations():
    text = ("id,nombre,tipo,area,duracion_anios,pension_mensual_min_soles_ref,pension_mensual_max_soles_ref,"
            "requisitos,cursos_relacionados,intereses_afines,salidas_laborales\n"
            "C14,Odontología,Carrera universitaria,Salud,5,0,3000,Secundaria completa; examen de admisión; "
            "costo de instrumental,Ciencia y Tecnología,salud; trabajo manual de precisión,Consultorio\n"
            "C26,Diseño Gráfico,Carrera universitaria,Arte y diseño,5,600,2300,Secundaria completa; algunas "
            "instituciones piden prueba de aptitud,Arte y Cultura; Comunicación,dibujar; diseño,Ilustración\n"
            "C29,Soporte TI,Programa técnico,Tecnología,3,0,700,Secundaria completa,Matemática,reparar equipos,Soporte\n")
    out = csv_loader.parse_csv(text, "carreras")
    assert out["unmapped_columns"] == [] and out["errors"] == []
    c14, c26, c29 = out["rows"]
    assert c14["intereses_relacionados"] == ["salud", "trabajo manual de precisión"]
    assert c14["cursos_relacionados"] == ["Ciencia y Tecnología"]
    assert c14["examen_admision"] == "Sí" and c14["costos_adicionales"] == "costo de instrumental"
    assert c14["opcion_publica"] == "Sí"
    assert c26["examen_admision"] == "Depende de la institución" and c26["opcion_publica"] is None
    assert c29["examen_admision"] is None  # no se puede deducir: queda "Por completar"
    assert c29["becas"] is None


def test_perfiles_real_format():
    text = ("id,edad,grado,ciudad,intereses,fortalezas,nota_Matemática,presupuesto_mensual_soles,preferencia,preocupacion\n"
            "P01,16,5.° de secundaria,Lima,tecnología; programar,lógica; paciencia,AD,800,carrera corta,que sea muy cara\n")
    out = csv_loader.parse_csv(text, "perfiles")
    assert out["errors"] == []
    p = out["rows"][0]
    assert p["presupuesto_mensual_soles"] == 800 and p["preocupacion"] == "que sea muy cara"
    assert p["extra"] == {"nota_Matemática": "AD"}


def test_roundtrip_csv():
    rows = csv_loader.parse_csv(SAMPLE_CSV, "carreras")["rows"]
    again = csv_loader.parse_csv(csv_loader.to_csv(rows, "carreras"), "carreras")["rows"]
    assert [r["id"] for r in again] == [r["id"] for r in rows]
    assert again[1]["intereses_relacionados"] == rows[1]["intereses_relacionados"]
