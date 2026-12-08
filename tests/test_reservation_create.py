import pytest

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
REQUIRED = "필수 항목을 모두 입력해 주세요."


def payload(**over):
    base = {"room_id": 1, "date": "2030-01-10", "start_time": "10:00", "end_time": "11:00"}
    base.update(over)
    return base


def test_AC_001_01_reservation_saved_and_shown(client):
    r = client.post("/api/reservations", json=payload())
    assert r.status_code == 201
    body = r.json()
    assert body["id"] >= 1
    assert body["room_id"] == 1
    assert (body["date"], body["start_time"], body["end_time"]) == ("2030-01-10", "10:00", "11:00")
    # 저장 확인
    listed = client.get("/api/reservations").json()
    assert len(listed) == 1 and listed[0]["id"] == body["id"]


def test_AC_001_01_overlap_returns_409_and_not_saved(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    r = client.post("/api/reservations", json=payload(start_time="10:30", end_time="11:30"))
    assert r.status_code == 409
    assert r.json()["detail"] == CONFLICT
    assert len(client.get("/api/reservations").json()) == 1


def test_AC_001_01_identical_resubmit_is_conflict(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    assert client.post("/api/reservations", json=payload()).status_code == 409


def test_AC_001_01_touching_boundary_allowed(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    r = client.post("/api/reservations", json=payload(start_time="11:00", end_time="12:00"))
    assert r.status_code == 201


def test_AC_001_01_other_room_or_date_allowed(client):
    assert client.post("/api/reservations", json=payload()).status_code == 201
    assert client.post("/api/reservations", json=payload(room_id=2)).status_code == 201
    assert client.post("/api/reservations", json=payload(date="2030-01-11")).status_code == 201


def test_AC_001_01_unknown_room_404(client):
    r = client.post("/api/reservations", json=payload(room_id=9999))
    assert r.status_code == 404
    assert r.json()["detail"] == "존재하지 않는 회의실입니다."


@pytest.mark.parametrize("missing", ["room_id", "date", "start_time", "end_time"])
def test_AC_001_02_missing_required_not_saved(client, missing):
    body = payload()
    del body[missing]
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 422
    assert r.json()["detail"] == REQUIRED
    assert client.get("/api/reservations").json() == []


@pytest.mark.parametrize(
    "over",
    [
        {"date": ""},
        {"start_time": ""},
        {"end_time": ""},
        {"room_id": None},
        {"date": "2030-13-40"},
        {"start_time": "25:00"},
        {"end_time": "9:5"},
    ],
)
def test_AC_001_02_empty_or_bad_format_not_saved(client, over):
    r = client.post("/api/reservations", json=payload(**over))
    assert r.status_code == 422
    assert r.json()["detail"] == REQUIRED
    assert client.get("/api/reservations").json() == []


def test_AC_001_02_end_not_after_start_rejected(client):
    r = client.post("/api/reservations", json=payload(start_time="11:00", end_time="10:00"))
    assert r.status_code == 422
    r = client.post("/api/reservations", json=payload(start_time="11:00", end_time="11:00"))
    assert r.status_code == 422
    assert client.get("/api/reservations").json() == []
