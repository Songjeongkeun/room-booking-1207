def book(client, name, room_id=1, date="2030-01-10", start="10:00", end="11:00"):
    body = {"room_id": room_id, "date": date, "start_time": start, "end_time": end}
    if name is not None:
        body["booker_name"] = name
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_AC_002_01_search_returns_only_matching_booker(client):
    book(client, "김철수", start="09:00", end="10:00")
    book(client, "이영희", start="10:00", end="11:00")
    book(client, "김철수", start="12:00", end="13:00")
    r = client.get("/api/reservations", params={"booker_name": "김철수"})
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 2
    assert all(x["booker_name"] == "김철수" for x in rows)
    for x in rows:
        assert set(x) == {
            "id", "room_id", "room_name", "date", "start_time", "end_time", "booker_name",
        }
        assert x["room_name"]


def test_AC_002_01_search_trims_whitespace(client):
    book(client, "김철수")
    r = client.get("/api/reservations", params={"booker_name": "  김철수  "})
    assert len(r.json()) == 1


def test_AC_002_01_no_match_returns_empty_array(client):
    book(client, "김철수")
    r = client.get("/api/reservations", params={"booker_name": "없는사람"})
    assert r.status_code == 200
    assert r.json() == []


def test_AC_002_02_empty_query_returns_all_without_error_or_save(client):
    book(client, "김철수", start="09:00", end="10:00")
    book(client, "이영희", start="10:00", end="11:00")
    for params in ({"booker_name": ""}, {"booker_name": "   "}, {}):
        r = client.get("/api/reservations", params=params)
        assert r.status_code == 200
        assert len(r.json()) == 2
    # 검색은 저장하지 않는다
    assert len(client.get("/api/reservations").json()) == 2
