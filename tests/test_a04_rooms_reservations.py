import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "a04_rr.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "dist"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    with TestClient(create_app()) as c:
        yield c


def test_AC_001_01_room_list_returns_name_and_capacity(client):
    r = client.get("/api/rooms")

    assert r.status_code == 200
    rooms = r.json()
    assert isinstance(rooms, list)
    assert len(rooms) == len(db.SEED_ROOMS)

    for room in rooms:
        assert set(room) == {"id", "name", "capacity"}
        assert isinstance(room["id"], int)
        assert isinstance(room["name"], str) and room["name"].strip()
        assert isinstance(room["capacity"], int) and room["capacity"] >= 1

    names = [room["name"] for room in rooms]
    assert len(names) == len(set(names))

    returned = [(room["name"], room["capacity"]) for room in rooms]
    assert returned == list(db.SEED_ROOMS)

    again = client.get("/api/rooms")
    assert again.status_code == 200
    assert again.json() == rooms


def test_AC_001_01_create_reservation_is_saved(client):
    # 회의실 목록에서 예약할 회의실을 고른다 (이름, 수용 인원 포함)
    rooms_res = client.get("/api/rooms")
    assert rooms_res.status_code == 200
    rooms = rooms_res.json()
    assert isinstance(rooms, list) and len(rooms) > 0
    room = rooms[0]
    assert set(room) == {"id", "name", "capacity"}
    assert isinstance(room["name"], str) and room["name"]
    assert isinstance(room["capacity"], int) and room["capacity"] >= 1

    assert db.count_reservations() == 0

    payload = {
        "room_id": room["id"],
        "date": "2099-07-15",
        "start_time": "14:00",
        "end_time": "15:30",
    }
    res = client.post("/api/reservations", json=payload)

    # 생성 응답: 201 + 화면에 표시할 저장 결과
    assert res.status_code == 201
    created = res.json()
    assert set(created) == {"id", "room_id", "date", "start_time", "end_time"}
    assert isinstance(created["id"], int)
    assert created["room_id"] == room["id"]
    assert created["date"] == "2099-07-15"
    assert created["start_time"] == "14:00"
    assert created["end_time"] == "15:30"

    # 실제로 저장되었는지 확인
    assert db.count_reservations() == 1

    # 저장된 예약이 조회 API로 다시 보이는지 확인 (화면 표시 근거)
    list_res = client.get("/api/reservations")
    assert list_res.status_code == 200
    rows = list_res.json()
    assert len(rows) == 1
    saved = rows[0]
    assert saved["id"] == created["id"]
    assert saved["room_id"] == room["id"]
    assert saved["room_name"] == room["name"]
    assert saved["date"] == "2099-07-15"
    assert saved["start_time"] == "14:00"
    assert saved["end_time"] == "15:30"

    # 같은 요청을 다시 보내면 겹침으로 거부되고 추가 저장되지 않는다
    dup = client.post("/api/reservations", json=payload)
    assert dup.status_code == 409
    assert db.count_reservations() == 1


def test_AC_001_01_overlapping_reservation_rejected_and_not_saved(client):
    rooms = client.get("/api/rooms")
    assert rooms.status_code == 200
    room_id = rooms.json()[0]["id"]

    first = client.post(
        "/api/reservations",
        json={
            "room_id": room_id,
            "date": "2099-07-01",
            "start_time": "10:00",
            "end_time": "11:00",
            "booker_name": "홍길동",
        },
    )
    assert first.status_code == 201
    saved = first.json()
    assert saved["room_id"] == room_id
    assert saved["date"] == "2099-07-01"
    assert saved["start_time"] == "10:00"
    assert saved["end_time"] == "11:00"
    assert db.count_reservations() == 1

    before_list = client.get("/api/reservations").json()
    assert len(before_list) == 1

    overlapping = [
        ("10:30", "11:30"),
        ("09:30", "10:30"),
        ("10:00", "11:00"),
        ("10:15", "10:45"),
        ("09:00", "12:00"),
    ]
    for start, end in overlapping:
        r = client.post(
            "/api/reservations",
            json={
                "room_id": room_id,
                "date": "2099-07-01",
                "start_time": start,
                "end_time": end,
                "booker_name": "김철수",
            },
        )
        assert r.status_code == 409, (start, end)
        assert r.json()["detail"] == CONFLICT
        assert db.count_reservations() == 1

    after_list = client.get("/api/reservations").json()
    assert after_list == before_list
    assert client.get("/api/reservations", params={"booker_name": "김철수"}).json() == []
