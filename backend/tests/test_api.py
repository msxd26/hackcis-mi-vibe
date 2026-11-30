import io

from conftest import SAMPLE_CSV


def client(data_dir):
    import app as appmod
    appmod.app.config["TESTING"] = True
    return appmod.app.test_client()


def upload(c, query=""):
    return c.post(f"/api/admin/carreras/upload{query}", data={"file": (io.BytesIO(SAMPLE_CSV.encode()), "c.csv")})


def test_health_and_spa(data_dir, tmp_path, monkeypatch):
    import app as appmod
    c = client(data_dir)
    assert c.get("/health").json == {"status": "ok"}
    assert c.get("/api/public-config").json["data_ready"] is False

    monkeypatch.setattr(appmod, "FRONTEND", tmp_path / "sin-build")
    assert c.get("/").status_code == 503  # frontend sin compilar: mensaje claro, no un 404

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<cr-root></cr-root>", encoding="utf-8")
    (dist / "main.js").write_text("console.log(1)", encoding="utf-8")
    monkeypatch.setattr(appmod, "FRONTEND", dist)
    assert b"cr-root" in c.get("/").data
    assert b"cr-root" in c.get("/admin").data  # rutas de Angular → index.html
    assert c.get("/main.js").status_code == 200
    assert c.get("/api/no-existe").status_code == 404


def test_upload_edit_and_chat(data_dir):
    c = client(data_dir)
    assert upload(c, "?dry_run=1").json["rows"] == 5
    assert upload(c).json["guardadas"] == 5
    rows = c.get("/api/admin/carreras").json
    assert "examen_admision" in rows[0]["_faltantes"]

    row = {k: v for k, v in rows[0].items() if not k.startswith("_")}
    row["examen_admision"] = "Sí"
    assert c.put("/api/admin/carreras/T1", json=row).status_code == 200
    assert c.get("/api/carreras/T1").json["costo"]["examen_admision"] == "Sí"
    assert c.put("/api/admin/carreras/T1", json={**row, "nombre": ""}).status_code == 400

    assert c.get("/api/public-config").json["data_ready"] is True
    r = c.post("/api/chat", json={"action": "init"})
    assert r.json["messages"][0]["buttons"][0]["action"] == "start"
    assert "Dise" in c.get("/api/admin/carreras/export").data.decode("utf-8")


def test_merge_upload_keeps_admin_edits(data_dir):
    c = client(data_dir)
    upload(c)
    row = {k: v for k, v in c.get("/api/admin/carreras").json[0].items() if not k.startswith("_")}
    c.put("/api/admin/carreras/T1", json={**row, "becas": "Beca 18"})
    upload(c, "?mode=merge")
    t1 = next(r for r in c.get("/api/admin/carreras").json if r["id"] == "T1")
    assert t1["becas"] == "Beca 18"


def test_config_masks_key(data_dir):
    c = client(data_dir)
    r = c.put("/api/admin/config", json={"gemini_api_key": "secret-1234", "umbral_alta": "70", "llm_enabled": "No"})
    assert r.status_code == 200
    assert r.json["gemini_api_key"].endswith("1234") and "secret" not in r.json["gemini_api_key"]
    assert c.get("/api/admin/config").json["umbral_alta"] == 70
    # reenviar el valor enmascarado no sobrescribe la clave real
    c.put("/api/admin/config", json={"gemini_api_key": r.json["gemini_api_key"]})
    import storage
    assert storage.get_config()["gemini_api_key"] == "secret-1234"
    assert c.put("/api/admin/config", json={"budget_filter_mode": "otro"}).status_code == 400


def test_admin_token(data_dir, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "abc")
    c = client(data_dir)
    assert c.get("/api/admin/carreras").status_code == 401
    assert c.get("/api/admin/carreras", headers={"X-Admin-Token": "abc"}).status_code == 200


def test_rejects_long_message(data_dir):
    c = client(data_dir)
    assert c.post("/api/chat", json={"message": "x" * 1001}).status_code == 400
