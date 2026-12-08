import uuid


def _book(client, booker_name, room_id, date, start, end):
    body = {
        "room_id": room_id,
        "date": date,
        "start_time": start,
        "end_time": end,
        "booker_name": booker_name,
    }
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["id"] >= 1
    return created


def test_AC_002_01_search_by_booker_name_returns_only_matching(client):
    suffix = uuid.uuid4().hex[:6]
    target = f"김철수_{suffix}"
    other = f"이영희_{suffix}"
    similar = f"{target}2"

    rooms = client.get("/api/rooms").json()
    assert len(rooms) >= 2
    room_names = {room["id"]: room["name"] for room in rooms}
    room1, room2 = rooms[0]["id"], rooms[1]["id"]

    t_late = _book(client, target, room1, "2030-03-01", "09:00", "10:00")
    _book(client, other, room1, "2030-01-10", "10:00", "11:00")
    t_early = _book(client, target, room2, "2030-01-05", "15:00", "16:00")
    _book(client, similar, room2, "2030-01-06", "09:00", "10:00")

    before = client.get("/api/reservations")
    assert before.status_code == 200
    all_rows = before.json()
    assert len(all_rows) == 4

    r = client.get("/api/reservations", params={"booker_name": target})
    assert r.status_code == 200
    rows = r.json()
    assert isinstance(rows, list)

    # 예약자 이름이 완전히 일치하는 예약만 반환된다
    assert len(rows) == 2
    assert all(row["booker_name"] == target for row in rows)
    assert {row["id"] for row in rows} == {t_late["id"], t_early["id"]}
    assert all(row["booker_name"] not in (other, similar) for row in rows)

    # 화면 표시에 필요한 항목(회의실 이름 포함)이 모두 담겨 있다
    for row in rows:
        assert set(row) == {
            "id", "room_id", "room_name", "date", "start_time", "end_time", "booker_name",
        }
        assert row["room_name"] == room_names[row["room_id"]]

    # 저장된 값이 그대로 조회되고 날짜 → 시작 시각 오름차순이다
    assert [(row["id"], row["room_id"], row["date"], row["start_time"], row["end_time"]) for row in rows] == [
        (t_early["id"], room2, "2030-01-05", "15:00", "16:00"),
        (t_late["id"], room1, "2030-03-01", "09:00", "10:00"),
    ]

    # 검색은 읽기 전용이라 저장된 데이터가 바뀌지 않는다
    after = client.get("/api/reservations")
    assert after.status_code == 200
    assert after.json() == all_rows
