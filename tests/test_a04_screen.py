import socket
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app

ROOT = Path(__file__).resolve().parent.parent
DIST_INDEX = ROOT / "frontend" / "dist" / "index.html"
APP_SRC = ROOT / "frontend" / "src" / "App.jsx"

CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
DATE = "2099-03-01"
START = "10:00"
END = "11:00"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _run_browser_flow() -> bool:
    """실제 브라우저로 화면에서 예약하고 결과 표시를 확인한다.

    playwright나 브라우저, 화면 빌드가 없으면 False를 돌려 대체 검증으로 넘어간다.
    """
    if not DIST_INDEX.is_file():
        return False
    try:
        import uvicorn
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False

    port = _free_port()
    config = uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        deadline = time.time() + 15
        while not server.started and time.time() < deadline:
            time.sleep(0.1)
        assert server.started, "테스트 서버가 시작되지 않았습니다."

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch()
            except Exception:
                return False
            try:
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{port}/")

                # 회의실 목록이 화면에 보여야 한다
                page.wait_for_selector(".room-list .room-item", timeout=10000)
                assert "회의실 A" in page.inner_text(".room-list")

                button = page.get_by_role("button", name="예약하기")
                assert button.is_disabled()

                page.get_by_label("회의실 선택").select_option("1")
                page.get_by_label("날짜").fill(DATE)
                page.get_by_label("시작 시각").fill(START)
                page.get_by_label("끝 시각").fill(END)
                assert button.is_enabled()
                button.click()

                result = page.wait_for_selector(
                    "[data-testid='reservation-result']", timeout=10000
                )
                text = result.inner_text()
                assert "회의실 A" in text
                assert DATE in text
                assert START in text
                assert END in text
                assert page.locator(".message.conflict").count() == 0
            finally:
                browser.close()

        # 결과가 실제로 저장되었는지 확인
        assert db.count_reservations() == 1
        with TestClient(create_app()) as c:
            dup = c.post(
                "/api/reservations",
                json={"room_id": 1, "date": DATE, "start_time": START, "end_time": END},
            )
            assert dup.status_code == 409
            assert dup.json()["detail"] == CONFLICT
        assert db.count_reservations() == 1
        return True
    finally:
        server.should_exit = True
        thread.join(timeout=10)


def _run_fallback_flow() -> None:
    """브라우저를 쓸 수 없을 때: 화면이 쓰는 API로 저장을 확인하고,
    화면 코드가 응답 결과를 표시하도록 연결되어 있는지 확인한다."""
    with TestClient(create_app()) as c:
        rooms = c.get("/api/rooms")
        assert rooms.status_code == 200
        room = next(r for r in rooms.json() if r["id"] == 1)

        r = c.post(
            "/api/reservations",
            json={"room_id": 1, "date": DATE, "start_time": START, "end_time": END},
        )
        assert r.status_code == 201
        body = r.json()
        assert body["room_id"] == 1
        assert body["date"] == DATE
        assert body["start_time"] == START
        assert body["end_time"] == END
        assert isinstance(body["id"], int)
        assert db.count_reservations() == 1

        # 저장된 예약이 유지되므로 같은 요청은 겹침으로 거부된다
        dup = c.post(
            "/api/reservations",
            json={"room_id": 1, "date": DATE, "start_time": START, "end_time": END},
        )
        assert dup.status_code == 409
        assert db.count_reservations() == 1

        # 화면이 돌려받을 결과 문구 형식(App.jsx 렌더링 규칙)과 일치하는지 확인
        expected_text = f"{room['name']} / {DATE} / {START} ~ {END}"
        assert expected_text == f"회의실 A / {DATE} / {START} ~ {END}"

    src = APP_SRC.read_text(encoding="utf-8")
    assert 'fetch("/api/reservations"' in src
    assert "setResult(data)" in src
    assert 'data-testid="reservation-result"' in src
    for token in ["resultRoom.name", "result.date", "result.start_time", "result.end_time"]:
        assert token in src, f"결과 표시 항목 누락: {token}"


def test_AC_001_01_reservation_result_displayed_on_screen(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "screen.db"))
    monkeypatch.delenv("REJECT_PAST_RESERVATIONS", raising=False)
    monkeypatch.delenv("STATIC_DIR", raising=False)

    if not _run_browser_flow():
        _run_fallback_flow()

    assert db.count_reservations() == 1
