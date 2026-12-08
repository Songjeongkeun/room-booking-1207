import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
REQUIRED = "필수 항목을 모두 입력해 주세요."
NAME_REQUIRED = "이름을 입력해 주세요"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "create.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "dist"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    monkeypatch.delenv("REQUIRE_BOOKER_NAME", raising=False)
    with TestClient(create_app()) as c:
        yield c


def body(**over):
    data = {
        "room_id": 1,
        "date": "2030-05-20",
        "start_time": "10:00",
        "end_time": "11:00",
        "booker_name": "홍길동",
    }
    data.update(over)
    return {k: v for k, v in data.items() if v is not ...}


def test_AC_001_01_reservation_saved_and_returned(client):
    r = client.post("/api/reservations", json=body())
    assert r.status_code == 201
    saved = r.json()
    assert saved["id"] >= 1
    assert saved["room_id"] == 1
    assert (saved["date"], saved["start_time"], saved["end_time"]) == ("2030-05-20", "10:00", "11:00")
    assert saved["booker_name"] == "홍길동"
    listed = client.get("/api/reservations").json()
    assert [x["id"] for x in listed] == [saved["id"]]
    assert db.count_reservations() == 1


def test_AC_001_01_overlap_is_409_and_not_saved(client):
    assert client.post("/api/reservations", json=body()).status_code == 201
    for start, end in [("10:00", "11:00"), ("10:30", "11:30"), ("09:00", "10:30"), ("09:00", "12:00")]:
        r = client.post("/api/reservations", json=body(start_time=start, end_time=end))
        assert r.status_code == 409
        assert r.json()["detail"] == CONFLICT
    assert db.count_reservations() == 1


def test_AC_001_01_adjacent_other_room_and_other_date_allowed(client):
    assert client.post("/api/reservations", json=body()).status_code == 201
    # 맞닿는 경계는 겹침이 아니다
    assert client.post("/api/reservations", json=body(start_time="11:00", end_time="12:00")).status_code == 201
    assert client.post("/api/reservations", json=body(room_id=2)).status_code == 201
    assert client.post("/api/reservations", json=body(date="2030-05-21")).status_code == 201
    assert db.count_reservations() == 4


def test_AC_001_02_missing_required_fields_422_not_saved(client):
    for field in ["room_id", "date", "start_time", "end_time"]:
        r = client.post("/api/reservations", json=body(**{field: ...}))
        assert r.status_code == 422, field
        assert r.json()["detail"] == REQUIRED
    r = client.post("/api/reservations", json=body(date=""))
    assert r.status_code == 422 and r.json()["detail"] == REQUIRED
    r = client.post("/api/reservations", json=body(start_time="25:00"))
    assert r.status_code == 422 and r.json()["detail"] == REQUIRED
    assert db.count_reservations() == 0


def test_AC_001_02_unknown_room_404_and_end_before_start_422(client):
    r = client.post("/api/reservations", json=body(room_id=9999))
    assert r.status_code == 404
    assert r.json()["detail"] == "존재하지 않는 회의실입니다."
    r = client.post("/api/reservations", json=body(start_time="11:00", end_time="10:00"))
    assert r.status_code == 422
    r = client.post("/api/reservations", json=body(start_time="11:00", end_time="11:00"))
    assert r.status_code == 422
    assert db.count_reservations() == 0


def test_AC_001_02_save_failure_returns_500(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(db, "create_reservation", boom)
    r = client.post("/api/reservations", json=body())
    assert r.status_code == 500
    assert r.json()["detail"] == "예약을 저장하지 못했습니다. 다시 시도해 주세요."


@pytest.mark.parametrize("blank", ["", " ", "   ", "\t", "\u3000", " \u3000 "])
def test_AC_004_01_blank_booker_name_rejected_422(client, blank):
    r = client.post("/api/reservations", json=body(booker_name=blank))
    assert r.status_code == 422
    assert r.json()["detail"] == NAME_REQUIRED
    assert db.count_reservations() == 0


def test_AC_004_01_booker_name_is_trimmed_when_saved(client):
    r = client.post("/api/reservations", json=body(booker_name="  홍길동  "))
    assert r.status_code == 201
    assert r.json()["booker_name"] == "홍길동"
    listed = client.get("/api/reservations").json()
    assert listed[0]["booker_name"] == "홍길동"


def test_AC_004_02_blank_name_even_with_other_fields_missing_uses_name_notice(client):
    r = client.post("/api/reservations", json={"booker_name": "   "})
    assert r.status_code == 422
    assert r.json()["detail"] == NAME_REQUIRED
    assert db.count_reservations() == 0


def test_AC_004_02_missing_name_policy_is_configurable(client, monkeypatch):
    # TODO(결정 필요) 항목: 기본은 이름 선택, REQUIRE_BOOKER_NAME=true 면 필수
    r = client.post("/api/reservations", json=body(booker_name=...))
    assert r.status_code == 201
    monkeypatch.setenv("REQUIRE_BOOKER_NAME", "true")
    r = client.post("/api/reservations", json=body(booker_name=..., room_id=2))
    assert r.status_code == 422
    assert r.json()["detail"] == NAME_REQUIRED
    assert db.count_reservations() == 1
