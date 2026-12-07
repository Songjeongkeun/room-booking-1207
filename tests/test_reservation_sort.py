from tests.test_reservation_search import book


def keys(rows):
    return [(r["date"], r["start_time"], r["end_time"], r["id"]) for r in rows]


def test_AC_003_01_sorted_by_date_then_start_time(client):
    book(client, "A", date="2030-02-01", start="09:00", end="10:00")
    book(client, "B", date="2030-01-10", start="14:00", end="15:00")
    book(client, "C", date="2030-01-10", start="08:00", end="09:00")
    book(client, "D", date="2030-01-09", start="18:00", end="19:00")
    rows = client.get("/api/reservations").json()
    assert [(r["date"], r["start_time"]) for r in rows] == [
        ("2030-01-09", "18:00"),
        ("2030-01-10", "08:00"),
        ("2030-01-10", "14:00"),
        ("2030-02-01", "09:00"),
    ]


def test_AC_003_01_tie_break_end_time_then_id(client):
    # 같은 날짜·시작 시각(서로 다른 회의실): 끝 시각 → id 순
    a = book(client, "A", room_id=1, start="10:00", end="12:00")
    b = book(client, "B", room_id=2, start="10:00", end="11:00")
    c = book(client, "C", room_id=3, start="10:00", end="11:00")
    rows = client.get("/api/reservations").json()
    assert [r["id"] for r in rows] == [b["id"], c["id"], a["id"]]


def test_AC_003_01_search_results_also_sorted(client):
    book(client, "김철수", date="2030-03-01", start="09:00", end="10:00")
    book(client, "이영희", date="2030-01-01", start="09:00", end="10:00")
    book(client, "김철수", date="2030-01-05", start="15:00", end="16:00")
    rows = client.get("/api/reservations", params={"booker_name": "김철수"}).json()
    assert [r["date"] for r in rows] == ["2030-01-05", "2030-03-01"]


def test_AC_003_02_sorting_does_not_change_data_and_is_repeatable(client):
    book(client, "A", date="2030-02-01")
    book(client, "B", date="2030-01-01")
    first = client.get("/api/reservations").json()
    second = client.get("/api/reservations").json()
    assert first == second
    assert keys(first) == sorted(keys(first))
    assert len(first) == 2


def test_AC_003_02_empty_list_returns_empty_array(client):
    r = client.get("/api/reservations")
    assert r.status_code == 200
    assert r.json() == []
