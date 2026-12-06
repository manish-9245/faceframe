import io, json, zipfile
import pytest
from fastapi.testclient import TestClient
from faceframe import engine, server
from faceframe.telemetry import Telemetry

@pytest.fixture
def client(): return TestClient(server.app)

def make_gallery(n=3, kind="local"):
    """A finished job on disk with n images (no real photos needed)."""
    jid = f"t-{kind}-{n}"; d = server.JOBS / jid; (d / "site" / "view").mkdir(parents=True, exist_ok=True); (d / "data").mkdir(exist_ok=True)
    root = d / "src"; root.mkdir(exist_ok=True)
    media = []
    for i in range(n):
        (root / f"{i}.jpg").write_bytes(b"x" * 10); media.append({"id": i, "name": f"{i}.jpg", "rel": f"{i}.jpg", "type": "image", "w": 4, "h": 3, "bytes": 10, "thumb": f"thumbs/{i}.jpg", "view": f"view/{i}.jpg", "people": [1]})
    (d / "site" / "index.json").write_text(json.dumps({"job": jid, "title": "t", "media": media, "people": [{"id": 1, "name": "Person 1", "avatar": "a.jpg", "samples": [], "count": n, "faces": n}]}))
    (d / "data" / "meta.json").write_text(json.dumps({"root": str(root)}))
    (d / "job.json").write_text(json.dumps({"id": jid, "name": "t", "source": str(root), "kind": kind, "status": "done", "created": 1, "pid": 1}))
    return jid

def test_limit_must_be_a_number(client, tmp_path):
    r = client.post("/api/jobs", json={"source": str(tmp_path), "limit": "abc"}); assert r.status_code == 400
    r = client.post("/api/jobs", json={"source": str(tmp_path), "limit": "0"}); assert r.status_code == 400

def test_zip_ignores_out_of_range_ids(client):
    jid = make_gallery(3)
    r = client.get(f"/zip/{jid}", params={"ids": "0,99,2"}); assert r.status_code == 200
    assert sorted(zipfile.ZipFile(io.BytesIO(r.content)).namelist()) == ["0.jpg", "2.jpg"]

def test_zip_skips_a_missing_original(client):
    jid = make_gallery(3); (server.JOBS / jid / "src" / "1.jpg").unlink()
    r = client.get(f"/zip/{jid}"); assert r.status_code == 200
    assert sorted(zipfile.ZipFile(io.BytesIO(r.content)).namelist()) == ["0.jpg", "2.jpg"]

def test_export_survives_a_non_ascii_person_name(client):
    jid = make_gallery(2); f = server.JOBS / jid / "site" / "index.json"
    idx = json.loads(f.read_text()); idx["people"][0]["name"] = "आदित्य"; f.write_text(json.dumps(idx))
    r = client.get(f"/api/g/{jid}/export", params={"person": "1"}); assert r.status_code == 200
    assert "filename*=UTF-8''" in r.headers["content-disposition"]

def test_cross_origin_post_is_blocked(client):
    r = client.post("/api/settings", json={}, headers={"origin": "https://evil.example"}); assert r.status_code == 403

def test_same_origin_post_is_allowed(client):
    r = client.put("/api/settings", json={"google_api_key": ""}, headers={"origin": "http://testserver"}); assert r.status_code == 200

def test_unexpected_host_is_blocked_when_local_only(client):
    server.ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
    try:
        assert client.get("/api/jobs").status_code == 403                                   # Host: testserver
        assert client.get("/api/jobs", headers={"host": "localhost:8000"}).status_code == 200
        assert client.get("/api/jobs", headers={"host": "[::1]:8000"}).status_code == 200
    finally: server.ALLOWED_HOSTS = None

def test_telemetry_numbering_continues_after_a_rerun(tmp_path):
    t = Telemetry(tmp_path); t.emit("a"); t.emit("b"); t.f.close()
    t2 = Telemetry(tmp_path); t2.emit("c"); t2.f.close()
    assert [json.loads(l)["seq"] for l in (tmp_path / "events.jsonl").read_text().splitlines()] == [1, 2, 3]

def test_model_download_is_skipped_when_present(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "MODEL_DIR", tmp_path)
    for f in engine.MODEL_FILES: (tmp_path / f).write_bytes(b"x")
    monkeypatch.setattr(engine, "_fetch", lambda *a, **k: pytest.fail("must not download"))
    engine.ensure_model()

def test_model_download_falls_back_to_the_mirror_and_installs(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "MODEL_ROOT", tmp_path); monkeypatch.setattr(engine, "MODEL_DIR", tmp_path / "models" / "buffalo_l")
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as zf:
        for f in engine.MODEL_FILES: zf.writestr(f, "onnx")
    tried = []
    def fetch(url, part, progress):
        tried.append(url)
        if url == engine.MODEL_URLS[0]: raise OSError("timed out")
        part.write_bytes(z.getvalue()); progress and progress(1, 1)
    monkeypatch.setattr(engine, "_fetch", fetch); engine.ensure_model()
    assert tried == engine.MODEL_URLS and engine.have_model()

def test_exported_site_carries_its_data_so_it_opens_from_disk(client):
    jid = make_gallery(2)
    r = client.get(f"/api/g/{jid}/export"); assert r.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(r.content)); cfg = z.read("config.js").decode()
    assert "window.FG_STATIC=true" in cfg and "window.FG_DATA=" in cfg
    assert json.loads(cfg.split("window.FG_DATA=", 1)[1].rstrip(";\n"))["media"][0]["name"] == "0.jpg"
