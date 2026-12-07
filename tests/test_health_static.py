from fastapi.testclient import TestClient

from app.main import create_app


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_version_reads_env(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc123")
    assert client.get("/version").json() == {"sha": "abc123"}


def test_root_serves_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert 'id="root"' in r.text


def test_assets_served_same_server(client):
    r = client.get("/assets/app.js")
    assert r.status_code == 200
    assert "console.log" in r.text


def test_api_and_screen_same_server(client):
    assert client.get("/api/rooms").status_code == 200
    assert client.get("/").status_code == 200


def test_root_without_build_is_not_404(tmp_path, monkeypatch):
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "missing"))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    with TestClient(create_app()) as c:
        assert c.get("/").status_code != 404
        assert c.get("/health").status_code == 200
