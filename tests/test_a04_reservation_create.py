import sqlite3

import pytest

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."

REQUIRED_MESSAGE = "필수 항목을 모두 입력해 주세요."


def _payload(**over):
    base = {"room_id": 1, "date": "2030-01-10", "start_time": "10:00", "end_time": "11:00"}
    base.update(over)
    return base


def _valid_payload():
    return {"room_id": 1, "date": "2030-01-10", "start_time": "10:00", "end_time": "11:00"}


def test_AC_001_01_create_reservation_saved_and_listed(client):
    # 회의실 목록에서 예약할 회의실을 고른다 (이름, 수용 인원 포함)
    rooms_res = client.get("/api/rooms")
    assert rooms_res.status_code == 200
    rooms = rooms_res.json()
    assert isinstance(rooms, list) and len(rooms) >= 1
    room = rooms[0]
    assert isinstance(room["name"], str) and room["name"]
    assert isinstance(room["capacity"], int) and room["capacity"] >= 1

    # 예약 전에는 저장된 예약이 없다
    before = client.get("/api/reservations")
    assert before.status_code == 200
    assert before.json() == []

    # 회의실, 날짜, 시작 시각, 끝 시각을 골라 예약한다
    payload = {
        "room_id": room["id"],
        "date": "2030-05-20",
        "start_time": "14:00",
        "end_time": "15:30",
    }
    created = client.post("/api/reservations", json=payload)
    assert created.status_code == 201, created.text
    body = created.json()

    # 응답에 화면에 표시할 저장 결과가 담겨 있다
    assert isinstance(body["id"], int) and body["id"] >= 1
    assert body["room_id"] == room["id"]
    assert body["date"] == "2030-05-20"
    assert body["start_time"] == "14:00"
    assert body["end_time"] == "15:30"

    # 결과가 실제로 저장되어 예약 목록에 보인다
    listed_res = client.get("/api/reservations")
    assert listed_res.status_code == 200
    listed = listed_res.json()
    assert len(listed) == 1
    saved = listed[0]
    assert saved["id"] == body["id"]
    assert saved["room_id"] == room["id"]
    assert saved["room_name"] == room["name"]
    assert saved["date"] == "2030-05-20"
    assert saved["start_time"] == "14:00"
    assert saved["end_time"] == "15:30"

    # 다시 조회해도 같은 결과가 유지된다 (영속 저장 확인)
    again = client.get("/api/reservations").json()
    assert again == listed

    # 예약 결과를 보여줄 화면이 같은 서버에서 제공된다
    screen = client.get("/")
    assert screen.status_code == 200
    assert 'id="root"' in screen.text


def test_AC_001_01_overlapping_reservation_rejected_with_409_and_not_saved(client, tmp_path):
    # 회의실 목록에서 예약할 회의실을 고른다
    rooms = client.get("/api/rooms")
    assert rooms.status_code == 200
    room_list = rooms.json()
    assert len(room_list) >= 1
    room_id = room_list[0]["id"]

    # 첫 예약은 저장되고 결과(화면 표시용)가 반환된다
    first = client.post("/api/reservations", json=_payload(room_id=room_id))
    assert first.status_code == 201
    saved = first.json()
    assert saved["room_id"] == room_id
    assert (saved["date"], saved["start_time"], saved["end_time"]) == ("2030-01-10", "10:00", "11:00")

    # 같은 회의실·같은 날짜에 시간이 겹치는 여러 요청은 모두 409로 거부된다
    overlapping = [
        {"start_time": "10:30", "end_time": "11:30"},  # 뒤쪽 겹침
        {"start_time": "09:30", "end_time": "10:30"},  # 앞쪽 겹침
        {"start_time": "10:15", "end_time": "10:45"},  # 안쪽 포함
        {"start_time": "09:00", "end_time": "12:00"},  # 바깥 포함
        {"start_time": "10:00", "end_time": "11:00"},  # 동일 재전송
    ]
    for over in overlapping:
        r = client.post(
            "/api/reservations",
            json=_payload(room_id=room_id, booker_name="겹침시도", **over),
        )
        assert r.status_code == 409, (over, r.text)
        assert r.json()["detail"] == CONFLICT

    # API 목록 기준으로 첫 예약 1건만 저장되어 있다
    listed = client.get("/api/reservations")
    assert listed.status_code == 200
    rows = listed.json()
    assert len(rows) == 1
    assert rows[0]["id"] == saved["id"]
    assert (rows[0]["start_time"], rows[0]["end_time"]) == ("10:00", "11:00")
    assert rows[0]["booker_name"] is None

    # 거부된 예약자 이름으로 검색해도 결과가 없다
    searched = client.get("/api/reservations", params={"booker_name": "겹침시도"})
    assert searched.status_code == 200
    assert searched.json() == []

    # DB에도 실제로 1건만 저장되어 있다
    conn = sqlite3.connect(str(tmp_path / "test.db"))
    try:
        count = conn.execute("SELECT COUNT(*) FROM reservation").fetchone()[0]
    finally:
        conn.close()
    assert count == 1


@pytest.mark.parametrize(
    "field, mode",
    [
        ("room_id", "missing"),
        ("date", "missing"),
        ("start_time", "missing"),
        ("end_time", "missing"),
        ("room_id", "null"),
        ("date", "empty"),
        ("start_time", "empty"),
        ("end_time", "empty"),
        ("date", "blank"),
        ("start_time", "blank"),
        ("end_time", "blank"),
    ],
)
def test_AC_001_02_missing_required_field_returns_422_and_not_saved(client, field, mode):
    # 사전 상태: 저장된 예약이 없음
    before = client.get("/api/reservations")
    assert before.status_code == 200
    assert before.json() == []

    body = _valid_payload()
    if mode == "missing":
        del body[field]
    elif mode == "null":
        body[field] = None
    elif mode == "empty":
        body[field] = ""
    elif mode == "blank":
        body[field] = "   "

    r = client.post("/api/reservations", json=body)

    # 저장되지 않고 안내 문구가 응답된다
    assert r.status_code == 422
    data = r.json()
    assert data == {"detail": REQUIRED_MESSAGE}
    assert "id" not in data

    # 실제로 저장되지 않았는지 목록으로 확인
    after = client.get("/api/reservations")
    assert after.status_code == 200
    assert after.json() == []

    # 같은 슬롯에 정상 요청을 보내면 충돌 없이 저장된다(실패 요청이 일부라도 저장되지 않았음)
    ok = client.post("/api/reservations", json=_valid_payload())
    assert ok.status_code == 201
    assert len(client.get("/api/reservations").json()) == 1
