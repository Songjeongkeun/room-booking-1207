import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
REQUIRED = "필수 항목을 모두 입력해 주세요."


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "rr.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    with TestClient(create_app()) as c:
        yield c


def body(**over):
    data = {"room_id": 1, "date": "2099-05-01", "start_time": "10:00", "end_time": "11:00"}
    data.update(over)
    return data


def test_AC_001_01_rooms_list_has_name_and_capacity(client):
    r = client.get("/api/rooms")
    assert r.status_code == 200
    rooms = r.json()
    assert rooms
    for room in rooms:
        assert set(room) == {"id", "name", "capacity"}


def test_AC_001_01_reservation_saved_and_result_returned(client):
    r = client.post("/api/reservations", json=body(booker_name="홍길동"))
    assert r.status_code == 201
    data = r.json()
    assert set(data) == {"id", "room_id", "date", "start_time", "end_time"}
    assert data["start_time"] == "10:00" and data["end_time"] == "11:00"
    assert db.count_reservations() == 1


def test_AC_001_01_overlap_returns_409_and_not_saved(client):
    assert client.post("/api/reservations", json=body()).status_code == 201
    r = client.post("/api/reservations", json=body(start_time="10:30", end_time="11:30"))
    assert r.status_code == 409
    assert r.json()["detail"] == CONFLICT
    assert db.count_reservations() == 1
    # 맞닿는 시간, 다른 회의실은 허용
    assert client.post("/api/reservations", json=body(start_time="11:00", end_time="12:00")).status_code == 201
    assert client.post("/api/reservations", json=body(room_id=2)).status_code == 201


@pytest.mark.parametrize("field", ["room_id", "date", "start_time", "end_time"])
def test_AC_001_02_missing_required_field_not_saved(client, field):
    data = body()
    del data[field]
    r = client.post("/api/reservations", json=data)
    assert r.status_code == 422
    assert r.json()["detail"] == REQUIRED
    assert db.count_reservations() == 0


def test_AC_001_02_empty_values_and_unknown_room(client):
    assert client.post("/api/reservations", json=body(date="")).status_code == 422
    assert client.post("/api/reservations", json={}).status_code == 422
    assert db.count_reservations() == 0
    r = client.post("/api/reservations", json=body(room_id=9999))
    assert r.status_code == 404
    assert db.count_reservations() == 0


def test_AC_001_02_save_failure_returns_500(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("fail")

    monkeypatch.setattr(db, "create_reservation", boom)
    r = client.post("/api/reservations", json=body())
    assert r.status_code == 500
    assert r.json()["detail"] == "예약을 저장하지 못했습니다. 다시 시도해 주세요."
