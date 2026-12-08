"""프론트엔드 소스 정적 검사(SCR-002, SCR-003)."""
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"
FORBIDDEN = [".sort(", ".reverse(", ".filter(", "localeCompare"]


def read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def test_AC_002_01_search_page_elements():
    page = read("components/ReservationSearchPage.jsx")
    for text in ["예약 목록", "예약자 이름 검색", "검색", "검색 결과가 없습니다.", "no_results", "getReservations"]:
        assert text in page, text
    api = read("api.js")
    assert "booker_name" in api and "trim()" in api
    table = read("components/ReservationTable.jsx")
    for header in ["예약자 이름", "회의실", "날짜", "시작 시각", "끝 시각"]:
        assert f"<th>{header}</th>" in table


def test_AC_002_02_blank_search_shows_all_and_keeps_list_on_failure():
    page = read("components/ReservationSearchPage.jsx")
    assert "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요." in page
    assert "직전 목록" in page
    assert "search(query)" in page


def test_AC_003_01_sorted_list_shows_server_order_without_client_sort():
    page = read("components/ReservationSortedListPage.jsx")
    assert "<h1>예약 목록</h1>" in page
    assert "<ReservationTable reservations={reservations} />" in page
    for name in [
        "components/ReservationSortedListPage.jsx",
        "components/ReservationSearchPage.jsx",
        "components/ReservationTable.jsx",
    ]:
        src = read(name)
        for bad in FORBIDDEN:
            assert bad not in src, f"{name}: {bad}"


def test_AC_003_02_failure_notice_and_app_layout_includes_all_screens():
    page = read("components/ReservationSortedListPage.jsx")
    assert "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요." in page
    app = read("App.jsx")
    for name in ["ReservationPage", "ReservationSearchPage", "ReservationSortedListPage"]:
        assert name in app
