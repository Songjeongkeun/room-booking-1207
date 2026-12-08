from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def static_client(tmp_path, monkeypatch):
    static = tmp_path / "dist"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text(
        '<!doctype html><div id="root"></div><script src="/assets/app.js"></script>',
        encoding="utf-8",
    )
    (static / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    monkeypatch.setenv("STATIC_DIR", str(static))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    with TestClient(create_app()) as c:
        yield c


def test_AC_001_01_root_serves_index(static_client):
    r = static_client.get("/")
    assert r.status_code == 200
    assert 'id="root"' in r.text


def test_AC_001_01_assets_served_same_server(static_client):
    r = static_client.get("/assets/app.js")
    assert r.status_code == 200
    assert "console.log" in r.text


def test_AC_001_01_api_and_screen_same_server(static_client):
    assert static_client.get("/api/rooms").status_code == 200
    assert static_client.get("/health").json() == {"status": "ok"}


def test_AC_001_02_root_without_build_not_404(tmp_path, monkeypatch):
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "missing"))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    with TestClient(create_app()) as c:
        assert c.get("/").status_code != 404


def test_AC_001_02_screen_source_has_required_texts():
    app_src = (ROOT / "frontend" / "src" / "App.jsx").read_text(encoding="utf-8")
    for text in [
        "회의실 예약",
        "회의실 선택",
        "날짜",
        "시작 시각",
        "끝 시각",
        "예약하기",
        "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다.",
        "reservation_conflict",
    ]:
        assert text in app_src
    # 네 항목이 모두 선택될 때만 버튼 활성화
    assert "roomId && date && startTime && endTime" in app_src
