import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "search.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    with TestClient(create_app()) as c:
        yield c


def reserve(client, name, date, start, end, room_id=1):
    r = client.post(
        "/api/reservations",
        json={
            "room_id": room_id,
            "date": date,
            "start_time": start,
            "end_time": end,
            "booker_name": name,
        },
    )
    assert r.status_code == 201


@pytest.fixture()
def seeded(client):
    reserve(client, "홍길동", "2099-06-02", "09:00", "10:00")
    reserve(client, "김철수", "2099-06-01", "13:00", "14:00", room_id=2)
    reserve(client, "홍길동", "2099-06-01", "09:00", "10:00")
    return client


def test_AC_002_01_search_returns_only_matching_booker(seeded):
    r = seeded.get("/api/reservations", params={"booker_name": "홍길동"})
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 2
    assert all(x["booker_name"] == "홍길동" for x in rows)
    assert set(rows[0]) == {"id", "room_id", "room_name", "date", "start_time", "end_time", "booker_name"}
    assert rows[0]["room_name"] == "회의실 A"
    # 날짜·시작 시각 순
    assert [x["date"] for x in rows] == ["2099-06-01", "2099-06-02"]


def test_AC_002_01_trims_whitespace_and_no_match_is_empty_list(seeded):
    assert len(seeded.get("/api/reservations", params={"booker_name": "  김철수 "}).json()) == 1
    r = seeded.get("/api/reservations", params={"booker_name": "없는사람"})
    assert r.status_code == 200
    assert r.json() == []


def test_AC_002_02_blank_search_returns_all_without_error_or_change(seeded):
    before = db.count_reservations()
    for params in ({}, {"booker_name": ""}, {"booker_name": "   "}):
        r = seeded.get("/api/reservations", params=params)
        assert r.status_code == 200
        assert len(r.json()) == 3
    assert db.count_reservations() == before


def test_AC_002_02_list_failure_returns_500(seeded, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("fail")

    monkeypatch.setattr(db, "list_reservations", boom)
    r = seeded.get("/api/reservations")
    assert r.status_code == 500
    assert r.json()["detail"] == "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요."
