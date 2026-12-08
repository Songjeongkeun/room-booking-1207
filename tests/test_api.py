import threading

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
REQUIRED = "필수 항목을 모두 입력해 주세요."


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    with TestClient(create_app()) as c:
        yield c


def payload(room_id=1, date="2099-01-01", start="10:00", end="11:00"):
    return {"room_id": room_id, "date": date, "start_time": start, "end_time": end}


def test_AC_001_01_list_rooms(client):
    r = client.get("/api/rooms")
    assert r.status_code == 200
    rooms = r.json()
    assert len(rooms) >= 1
    for room in rooms:
        assert set(room) == {"id", "name", "capacity"}


def test_AC_001_01_reservation_saved(client):
    r = client.post("/api/reservations", json=payload())
    assert r.status_code == 201
    body = r.json()
    assert body["room_id"] == 1
    assert body["date"] == "2099-01-01"
    assert body["start_time"] == "10:00"
    assert body["end_time"] == "11:00"
    assert isinstance(body["id"], int)
    assert db.count_reservations() == 1


def test_AC_001_01_overlap_conflict_not_saved(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    for start, end in [("10:00", "11:00"), ("10:30", "11:30"), ("09:30", "10:30"), ("09:00", "12:00"), ("10:15", "10:45")]:
        r = client.post("/api/reservations", json=payload(start=start, end=end))
        assert r.status_code == 409
        assert r.json()["detail"] == CONFLICT
    assert db.count_reservations() == 1


def test_AC_001_01_adjacent_allowed(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    assert client.post("/api/reservations", json=payload(start="11:00", end="12:00")).status_code == 201
    assert client.post("/api/reservations", json=payload(start="09:00", end="10:00")).status_code == 201
    assert db.count_reservations() == 3


def test_AC_001_01_other_room_or_date_allowed(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    assert client.post("/api/reservations", json=payload(room_id=2)).status_code == 201
    assert client.post("/api/reservations", json=payload(date="2099-01-02")).status_code == 201


def test_AC_001_01_concurrent_requests_single_save(client):
    results = []

    def worker():
        try:
            db.create_reservation(1, "2099-02-01", "10:00", "11:00")
            results.append("ok")
        except db.ReservationConflict:
            results.append("conflict")

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 1
    assert results.count("conflict") == 7
    assert db.count_reservations() == 1


@pytest.mark.parametrize("field", ["room_id", "date", "start_time", "end_time"])
def test_AC_001_02_missing_field_422(client, field):
    body = payload()
    del body[field]
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 422
    assert r.json()["detail"] == REQUIRED
    assert db.count_reservations() == 0


@pytest.mark.parametrize("field", ["date", "start_time", "end_time"])
def test_AC_001_02_empty_field_422(client, field):
    body = payload()
    body[field] = ""
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 422
    assert r.json()["detail"] == REQUIRED
    assert db.count_reservations() == 0


def test_AC_001_02_bad_format_422(client):
    assert client.post("/api/reservations", json=payload(date="2099-13-45")).status_code == 422
    assert client.post("/api/reservations", json=payload(start="25:00")).status_code == 422
    assert client.post("/api/reservations", json=payload(room_id=None)).status_code == 422
    assert db.count_reservations() == 0


def test_AC_001_02_end_not_after_start_422(client):
    assert client.post("/api/reservations", json=payload(start="11:00", end="10:00")).status_code == 422
    assert client.post("/api/reservations", json=payload(start="10:00", end="10:00")).status_code == 422
    assert db.count_reservations() == 0


def test_AC_001_02_unknown_room_404(client):
    r = client.post("/api/reservations", json=payload(room_id=9999))
    assert r.status_code == 404
    assert r.json()["detail"] == "존재하지 않는 회의실입니다."
    assert db.count_reservations() == 0


def test_AC_001_02_save_failure_500(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(db, "create_reservation", boom)
    r = client.post("/api/reservations", json=payload())
    assert r.status_code == 500
    assert r.json()["detail"] == "예약을 저장하지 못했습니다. 다시 시도해 주세요."


def test_AC_001_01_rooms_failure_500(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(db, "list_rooms", boom)
    r = client.get("/api/rooms")
    assert r.status_code == 500
    assert r.json()["detail"] == "회의실 목록을 불러오지 못했습니다."


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_version(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc123")
    r = client.get("/version")
    assert r.status_code == 200
    assert r.json() == {"sha": "abc123"}
