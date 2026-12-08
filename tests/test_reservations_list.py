import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "list.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "dist"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    monkeypatch.delenv("REQUIRE_BOOKER_NAME", raising=False)
    with TestClient(create_app()) as c:
        yield c


def book(client, name, room_id, date, start, end):
    r = client.post(
        "/api/reservations",
        json={"room_id": room_id, "date": date, "start_time": start, "end_time": end, "booker_name": name},
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_AC_002_01_search_by_booker_name_returns_only_matches(client):
    a = book(client, "김철수", 1, "2030-03-01", "09:00", "10:00")
    book(client, "이영희", 1, "2030-01-01", "09:00", "10:00")
    c = book(client, "김철수", 2, "2030-01-05", "15:00", "16:00")
    r = client.get("/api/reservations", params={"booker_name": "김철수"})
    assert r.status_code == 200
    rows = r.json()
    assert [x["id"] for x in rows] == [c["id"], a["id"]]
    for x in rows:
        assert x["booker_name"] == "김철수"
        assert x["room_name"]
        assert set(x.keys()) == {"id", "room_id", "room_name", "date", "start_time", "end_time", "booker_name"}
    # 앞뒤 공백은 제거 후 비교
    r = client.get("/api/reservations", params={"booker_name": "  김철수 "})
    assert [x["id"] for x in r.json()] == [c["id"], a["id"]]


def test_AC_002_01_no_match_returns_empty_array_and_search_is_read_only(client):
    book(client, "김철수", 1, "2030-03-01", "09:00", "10:00")
    r = client.get("/api/reservations", params={"booker_name": "없는사람"})
    assert r.status_code == 200
    assert r.json() == []
    assert db.count_reservations() == 1


def test_AC_002_02_blank_query_returns_all_without_error(client):
    # 검색은 저장이 아니므로 빈 검색어는 오류 없이 전체 목록(명세 제안)
    book(client, "김철수", 1, "2030-03-01", "09:00", "10:00")
    book(client, "이영희", 1, "2030-03-02", "09:00", "10:00")
    for params in [{}, {"booker_name": ""}, {"booker_name": "   "}]:
        r = client.get("/api/reservations", params=params)
        assert r.status_code == 200
        assert len(r.json()) == 2


def test_AC_002_02_list_failure_returns_500_notice(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(db, "list_reservations", boom)
    r = client.get("/api/reservations")
    assert r.status_code == 500
    assert r.json()["detail"] == "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요."


def test_AC_003_01_sorted_by_date_then_start_time(client):
    book(client, "가", 1, "2030-02-01", "09:00", "10:00")
    book(client, "나", 2, "2030-01-10", "14:00", "15:00")
    book(client, "다", 3, "2030-01-10", "08:00", "09:00")
    book(client, "라", 1, "2030-01-09", "18:00", "19:00")
    rows = client.get("/api/reservations").json()
    assert [(x["date"], x["start_time"]) for x in rows] == [
        ("2030-01-09", "18:00"),
        ("2030-01-10", "08:00"),
        ("2030-01-10", "14:00"),
        ("2030-02-01", "09:00"),
    ]


def test_AC_003_01_ties_broken_by_end_time_then_id_and_search_is_sorted(client):
    a = book(client, "같은이름", 1, "2030-01-10", "09:00", "10:00")
    b = book(client, "같은이름", 2, "2030-01-10", "09:00", "09:30")
    c = book(client, "같은이름", 3, "2030-01-10", "09:00", "09:30")
    rows = client.get("/api/reservations").json()
    assert [x["id"] for x in rows] == [b["id"], c["id"], a["id"]]
    rows = client.get("/api/reservations", params={"booker_name": "같은이름"}).json()
    assert [x["id"] for x in rows] == [b["id"], c["id"], a["id"]]


def test_AC_003_01_empty_list_is_empty_array(client):
    r = client.get("/api/reservations")
    assert r.status_code == 200
    assert r.json() == []


def test_AC_003_02_missing_required_input_is_not_saved_and_shows_notice(client):
    # 정렬 목록 자체에는 입력이 없으므로, 필수 입력 누락 시 저장되지 않고 안내가 오는지만 확인한다.
    r = client.post("/api/reservations", json={"room_id": 1})
    assert r.status_code == 422
    assert r.json()["detail"] == "필수 항목을 모두 입력해 주세요."
    assert client.get("/api/reservations").json() == []
