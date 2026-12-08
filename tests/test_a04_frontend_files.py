"""AC-001-01, AC-002-01 화면 테스트.

- AC-001-01: 예약하면 결과가 저장되고 예약 화면(SCR-001)에 표시되는지 확인한다.
- AC-002-01: 예약자 이름으로 검색하면 일치하는 예약만 화면 목록에 보인다.
"""
import re
from pathlib import Path
from urllib.parse import quote

from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def test_AC_001_01_reservation_page_shows_saved_result(tmp_path, monkeypatch):
    # 격리된 DB와 화면 빌드 결과를 준비한다.
    monkeypatch.setenv("DB_PATH", str(tmp_path / "a04.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(
        '<!doctype html><html lang="ko"><body><div id="root"></div></body></html>',
        encoding="utf-8",
    )
    monkeypatch.setenv("STATIC_DIR", str(dist))

    with TestClient(create_app()) as client:
        # 1) 화면 진입: `/`에서 React 화면이 제공된다.
        home = client.get("/")
        assert home.status_code == 200
        assert 'id="root"' in home.text

        # 2) 화면이 회의실 목록을 불러온다(이름 / 수용 인원).
        rooms_res = client.get("/api/rooms")
        assert rooms_res.status_code == 200
        rooms = rooms_res.json()
        assert rooms, "회의실 목록이 비어 있으면 예약할 수 없다"
        room = rooms[0]

        # 3) 화면의 '예약하기'와 같은 요청을 보낸다.
        before = db.count_reservations()
        payload = {
            "room_id": room["id"],
            "date": "2099-07-01",
            "start_time": "09:00",
            "end_time": "10:30",
        }
        res = client.post("/api/reservations", json=payload)
        assert res.status_code == 201
        result = res.json()

        # 4) 결과가 저장되었는지 확인한다.
        assert db.count_reservations() == before + 1
        saved = client.get("/api/reservations").json()
        matched = [
            r
            for r in saved
            if r["id"] == result["id"]
            and r["room_id"] == room["id"]
            and r["date"] == "2099-07-01"
            and r["start_time"] == "09:00"
            and r["end_time"] == "10:30"
        ]
        assert len(matched) == 1
        assert matched[0]["room_name"] == room["name"]

        # 응답에 화면 표시용 필드가 모두 들어 있다.
        for key in ("id", "room_id", "date", "start_time", "end_time"):
            assert key in result
        assert result["room_id"] == room["id"]
        assert result["date"] == "2099-07-01"
        assert result["start_time"] == "09:00"
        assert result["end_time"] == "10:30"

    # 5) 화면이 저장 결과를 표시하는지 확인한다(ReservationPage, SCR-001).
    page = _read("pages/ReservationPage.jsx")
    api = _read("api.js")

    # 예약 버튼이 POST /api/reservations를 호출한다.
    assert "예약하기" in page
    assert "createReservation" in page
    assert re.search(r'"/api/reservations"[\s\S]*method:\s*"POST"', api)

    # 성공 응답을 결과 상태에 저장한다.
    assert "setResult(res.data)" in page

    # 결과 영역이 렌더링되고, 응답 필드를 그대로 표시한다.
    result_block = re.search(
        r'data-testid="reservation-result"[\s\S]*?</p>', page
    )
    assert result_block, "예약 결과 표시 영역(reservation-result)이 없다"
    block = result_block.group(0)
    for field in ("result.date", "result.start_time", "result.end_time"):
        assert field in block, f"결과 영역에 {field} 표시가 없다"
    # 회의실은 이름으로 보여준다(목록에서 room_id로 찾음).
    assert "resultRoom.name" in block
    assert "r.id === result.room_id" in page

    # 결과 영역은 결과가 있을 때만 보인다.
    assert re.search(r"\{result && \(\s*<p[^>]*data-testid=\"reservation-result\"", page)


def test_AC_002_01_search_page_shows_matching_reservations(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "a04_search.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "dist"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)

    page = read("pages/ReservationSearchPage.jsx")
    api = read("api.js")

    # 1) 화면 구성: 제목, 검색 입력, 검색 버튼, 목록 영역
    assert "<h1>예약 목록</h1>" in page
    assert 'aria-label="예약자 이름 검색"' in page
    assert '<button type="submit">검색</button>' in page
    assert 'aria-label="예약 목록"' in page

    # 2) 검색 버튼(폼 제출) 시 입력한 검색어로 조회하고, 응답을 목록 상태에 반영
    assert "onSubmit={handleSubmit}" in page
    assert "search(query)" in page
    assert "getReservations(name)" in page
    assert "setReservations(res.data)" in page

    # 3) 목록 항목에 회의실 이름, 날짜, 시작~끝 시각, 예약자 이름이 표시됨
    assert "reservations.map(" in page
    for field in ["r.room_name", "r.date", "r.start_time", "r.end_time", "r.booker_name"]:
        assert field in page, f"화면 목록에 {field} 표시가 없습니다."

    # 4) 결과가 없으면 no_results 상태로 안내 문구 표시
    assert 'res.data.length === 0 ? "no_results"' in page
    assert "검색 결과가 없습니다." in page

    # 5) 화면이 보내는 요청 형식: 앞뒤 공백 제거 후 booker_name 쿼리로 전송
    assert ".trim()" in api
    assert "?booker_name=${encodeURIComponent(name)}" in api
    assert "/api/reservations" in api

    # 6) 실제 저장된 예약을 화면과 같은 요청으로 검색하면 일치하는 예약만 돌아온다
    with TestClient(create_app()) as client:
        seeds = [
            ("홍길동", 1, "2099-07-02", "09:00", "10:00"),
            ("김철수", 2, "2099-07-01", "13:00", "14:00"),
            ("홍길동", 1, "2099-07-01", "09:00", "10:00"),
        ]
        for name, room_id, date, start, end in seeds:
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
        assert db.count_reservations() == 3

        typed = "  홍길동 "
        name = typed.strip()
        r = client.get(f"/api/reservations?booker_name={quote(name)}")
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 2
        assert all(row["booker_name"] == "홍길동" for row in rows)
        assert [row["date"] for row in rows] == ["2099-07-01", "2099-07-02"]
        for row in rows:
            # 화면이 표시하는 필드가 모두 응답에 있어야 한다
            for key in ["id", "room_name", "date", "start_time", "end_time", "booker_name"]:
                assert key in row
            assert row["room_name"] == "회의실 A"

        # 일치하는 예약이 없으면 빈 배열 → 화면은 no_results 문구
        r = client.get(f"/api/reservations?booker_name={quote('없는사람')}")
        assert r.status_code == 200
        assert r.json() == []

        # 검색은 읽기 전용: 저장된 예약 수 변화 없음
        assert db.count_reservations() == 3
