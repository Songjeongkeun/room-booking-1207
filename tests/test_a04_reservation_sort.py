from datetime import datetime


def _create(client, booker_name, room_id, date, start_time, end_time):
    body = {
        "room_id": room_id,
        "date": date,
        "start_time": start_time,
        "end_time": end_time,
        "booker_name": booker_name,
    }
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["id"] >= 1
    assert created["room_id"] == room_id
    assert (created["date"], created["start_time"], created["end_time"]) == (
        date,
        start_time,
        end_time,
    )
    return created


def test_AC_003_01_reservations_sorted_by_date_then_start_time(client):
    # 날짜·시작 시각이 섞인 순서로 예약을 저장한다(같은 회의실·날짜는 시간이 겹치지 않게 구성).
    inputs = [
        ("가", 1, "2030-02-01", "09:00", "10:00"),
        ("나", 2, "2030-01-10", "14:00", "15:00"),
        ("다", 1, "2031-01-01", "08:00", "09:00"),
        ("라", 3, "2030-01-10", "08:00", "09:00"),
        ("마", 1, "2030-01-09", "18:00", "19:00"),
        ("바", 1, "2030-01-10", "09:30", "10:30"),
        ("사", 2, "2030-12-31", "23:00", "23:59"),
        ("아", 2, "2030-01-10", "10:00", "11:00"),
    ]
    created = [_create(client, *item) for item in inputs]
    created_ids = {c["id"] for c in created}

    r = client.get("/api/reservations")
    assert r.status_code == 200
    rows = r.json()

    # 저장 확인: 저장한 예약이 모두, 빠짐없이 목록에 보인다
    assert len(rows) == len(inputs)
    assert {row["id"] for row in rows} == created_ids

    # 화면 표시용 항목(예약자 이름, 회의실, 날짜, 시작·끝 시각)이 포함된다
    rooms = {room["id"]: room["name"] for room in client.get("/api/rooms").json()}
    by_id = {c["id"]: item for c, item in zip(created, inputs)}
    for row in rows:
        assert set(row) == {
            "id", "room_id", "room_name", "date", "start_time", "end_time", "booker_name",
        }
        booker, room_id, date, start, end = by_id[row["id"]]
        assert row["booker_name"] == booker
        assert row["room_id"] == room_id
        assert row["room_name"] == rooms[room_id]
        assert (row["date"], row["start_time"], row["end_time"]) == (date, start, end)

    # 정렬 확인: 날짜 오름차순, 같은 날짜는 시작 시각 오름차순
    assert [(row["date"], row["start_time"]) for row in rows] == [
        ("2030-01-09", "18:00"),
        ("2030-01-10", "08:00"),
        ("2030-01-10", "09:30"),
        ("2030-01-10", "10:00"),
        ("2030-01-10", "14:00"),
        ("2030-02-01", "09:00"),
        ("2030-12-31", "23:00"),
        ("2031-01-01", "08:00"),
    ]
    assert [row["booker_name"] for row in rows] == ["마", "라", "바", "아", "나", "가", "사", "다"]

    # 실제 날짜·시각 기준으로도 오름차순인지 확인
    moments = [datetime.strptime(f"{row['date']} {row['start_time']}", "%Y-%m-%d %H:%M") for row in rows]
    assert moments == sorted(moments)

    # 정렬은 데이터를 바꾸지 않고, 다시 조회해도 같은 순서로 보인다
    again = client.get("/api/reservations")
    assert again.status_code == 200
    assert again.json() == rows
