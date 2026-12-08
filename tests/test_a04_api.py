import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

REQUIRED_MESSAGE = "필수 항목을 모두 입력해 주세요."


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "a04_test.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    with TestClient(create_app()) as c:
        yield c


def _valid_payload():
    return {
        "room_id": 1,
        "date": "2099-03-15",
        "start_time": "14:00",
        "end_time": "15:00",
    }


def test_AC_001_01_create_reservation_is_saved(client):
    # 화면이 사용하는 회의실 목록에서 예약할 회의실을 고른다
    rooms_resp = client.get("/api/rooms")
    assert rooms_resp.status_code == 200
    rooms = rooms_resp.json()
    assert len(rooms) >= 1
    room = rooms[0]
    assert set(room) == {"id", "name", "capacity"}

    assert db.count_reservations() == 0

    request_body = {
        "room_id": room["id"],
        "date": "2099-03-15",
        "start_time": "14:00",
        "end_time": "15:30",
    }
    resp = client.post("/api/reservations", json=request_body)

    # 응답: 201과 함께 화면에 표시할 저장 결과를 돌려준다
    assert resp.status_code == 201
    body = resp.json()
    assert set(body) == {"id", "room_id", "date", "start_time", "end_time"}
    assert isinstance(body["id"], int)
    assert body["room_id"] == room["id"]
    assert body["date"] == "2099-03-15"
    assert body["start_time"] == "14:00"
    assert body["end_time"] == "15:30"

    # 화면은 결과의 room_id로 회의실 이름을 찾아 표시하므로 목록에서 찾을 수 있어야 한다
    displayed_room = next((r for r in rooms if r["id"] == body["room_id"]), None)
    assert displayed_room is not None
    assert displayed_room["name"] == room["name"]

    # 저장 확인: DB에 정확히 한 건이 응답과 같은 값으로 저장됨
    assert db.count_reservations() == 1
    conn = sqlite3.connect(db.get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT room_id, date, start_time, end_time, created_at FROM reservation WHERE id = ?",
            (body["id"],),
        ).fetchone()
    finally:
        conn.close()
    assert row is not None
    assert row["room_id"] == room["id"]
    assert row["date"] == "2099-03-15"
    assert row["start_time"] == "14:00"
    assert row["end_time"] == "15:30"
    assert row["created_at"]

    # 저장이 실제로 유지되는지: 같은 시간대 재요청은 겹침으로 거부되고 건수는 그대로
    again = client.post("/api/reservations", json=request_body)
    assert again.status_code == 409
    assert again.json()["detail"] == "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
    assert db.count_reservations() == 1


def test_AC_001_02_missing_required_field_not_saved(client):
    # 사전 조건: 저장된 예약이 없음
    assert db.count_reservations() == 0

    cases = []
    # 필수 항목 자체를 빼고 보낸 경우
    for field in ["room_id", "date", "start_time", "end_time"]:
        body = _valid_payload()
        del body[field]
        cases.append((f"missing:{field}", body))
    # 필수 항목을 빈 값으로 보낸 경우
    for field in ["date", "start_time", "end_time"]:
        body = _valid_payload()
        body[field] = ""
        cases.append((f"empty:{field}", body))
    for field in ["date", "start_time", "end_time"]:
        body = _valid_payload()
        body[field] = "   "
        cases.append((f"blank:{field}", body))
    body = _valid_payload()
    body["room_id"] = None
    cases.append(("null:room_id", body))
    # 모든 항목을 비운 경우
    cases.append(("all_empty", {}))

    for label, body in cases:
        r = client.post("/api/reservations", json=body)
        assert r.status_code == 422, f"{label}: status={r.status_code}, body={r.text}"
        data = r.json()
        assert data.get("detail") == REQUIRED_MESSAGE, f"{label}: detail={data!r}"
        assert "id" not in data, f"{label}: 저장 결과가 반환되면 안 됨: {data!r}"
        assert db.count_reservations() == 0, f"{label}: 예약이 저장되면 안 됨"

    # 누락 요청이 이후 정상 예약을 막지 않아야 함(부분 저장 없음 확인)
    ok = client.post("/api/reservations", json=_valid_payload())
    assert ok.status_code == 201
    assert ok.json()["date"] == "2099-03-15"
    assert ok.json()["start_time"] == "14:00"
    assert ok.json()["end_time"] == "15:00"
    assert db.count_reservations() == 1
