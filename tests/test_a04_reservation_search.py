import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "a04_search.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    with TestClient(create_app()) as c:
        yield c


def _reserve(client, booker_name, date, start, end, room_id=1):
    payload = {
        "room_id": room_id,
        "date": date,
        "start_time": start,
        "end_time": end,
    }
    if booker_name is not None:
        payload["booker_name"] = booker_name
    r = client.post("/api/reservations", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def test_AC_002_01_search_returns_only_matching_booker_name(client):
    # 준비: 여러 예약자의 예약을 저장한다.
    target_late = _reserve(client, "이영희", "2099-07-03", "14:00", "15:00", room_id=2)
    _reserve(client, "박민수", "2099-07-01", "09:00", "10:00", room_id=1)
    target_early = _reserve(client, "이영희", "2099-07-01", "11:00", "12:00", room_id=1)
    _reserve(client, "이영희2", "2099-07-02", "09:00", "10:00", room_id=1)
    _reserve(client, None, "2099-07-02", "13:00", "14:00", room_id=3)

    # 저장 확인: 모든 예약이 저장되어 있어야 한다.
    assert db.count_reservations() == 5
    all_rows = client.get("/api/reservations").json()
    assert len(all_rows) == 5

    before = db.count_reservations()

    # 실행: 예약자 이름으로 검색한다.
    r = client.get("/api/reservations", params={"booker_name": "이영희"})

    # 검증: 일치하는 예약만 반환된다(부분 일치 '이영희2', 이름 없는 예약 제외).
    assert r.status_code == 200
    rows = r.json()
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert all(row["booker_name"] == "이영희" for row in rows)
    assert {row["id"] for row in rows} == {target_early["id"], target_late["id"]}

    # 화면 표시에 필요한 필드(회의실 이름 포함)가 응답에 들어 있다.
    expected_keys = {"id", "room_id", "room_name", "date", "start_time", "end_time", "booker_name"}
    for row in rows:
        assert set(row) == expected_keys

    rooms = {room["id"]: room["name"] for room in client.get("/api/rooms").json()}
    for row in rows:
        assert row["room_name"] == rooms[row["room_id"]]

    # 날짜·시작 시각 오름차순 정렬
    assert [(row["date"], row["start_time"]) for row in rows] == [
        ("2099-07-01", "11:00"),
        ("2099-07-03", "14:00"),
    ]
    assert rows[0]["end_time"] == "12:00"
    assert rows[1]["end_time"] == "15:00"

    # 검색은 읽기 전용: 저장된 데이터가 변하지 않는다.
    assert db.count_reservations() == before

    # 일치 결과가 없으면 200 빈 배열(화면은 no_results 상태로 표시)
    r_none = client.get("/api/reservations", params={"booker_name": "존재하지않는사람"})
    assert r_none.status_code == 200
    assert r_none.json() == []
