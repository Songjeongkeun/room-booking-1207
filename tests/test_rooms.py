import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "rooms.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "dist"))
    with TestClient(create_app()) as c:
        yield c


def test_AC_001_01_rooms_list_has_name_and_capacity(client):
    # AC-001-01: 회의실 목록(이름, 수용 인원)을 볼 수 있다.
    r = client.get("/api/rooms")
    assert r.status_code == 200
    rooms = r.json()
    assert len(rooms) >= 1
    for room in rooms:
        assert set(room.keys()) == {"id", "name", "capacity"}
        assert isinstance(room["id"], int)
        assert room["name"]
        assert room["capacity"] >= 1


def test_AC_001_01_rooms_empty_returns_empty_array(client):
    conn = db.connect()
    conn.execute("DELETE FROM meeting_room")
    conn.close()
    r = client.get("/api/rooms")
    assert r.status_code == 200
    assert r.json() == []


def test_AC_001_01_rooms_failure_returns_500_message(client, monkeypatch):
    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr(db, "list_rooms", boom)
    r = client.get("/api/rooms")
    assert r.status_code == 500
    assert r.json()["detail"] == "회의실 목록을 불러오지 못했습니다."
