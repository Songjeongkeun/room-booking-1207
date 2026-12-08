from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


def read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


# ---- SCR-001 (AC-001-01, AC-001-02) ----
def test_AC_001_01_scr001_elements_and_texts():
    page = read("pages/ReservationPage.jsx")
    rooms = read("components/RoomListView.jsx")
    for text in ["회의실 예약", "회의실 선택", "날짜", "시작 시각", "끝 시각", "예약하기"]:
        assert text in page
    assert "createReservation" in page
    assert "회의실 목록" in rooms
    assert "room.capacity" in rooms and "room.name" in rooms


def test_AC_001_02_scr001_conflict_message_and_button_condition():
    page = read("pages/ReservationPage.jsx")
    assert "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다." in page
    assert "reservation_conflict" in page
    # 네 항목이 모두 선택될 때만 버튼 활성화
    assert "roomId && date && startTime && endTime" in page
    assert "disabled={!canSubmit}" in page


# ---- SCR-002 (AC-002-01, AC-002-02) ----
def test_AC_002_01_scr002_elements_and_texts():
    page = read("pages/ReservationSearchPage.jsx")
    table = read("components/ReservationTable.jsx")
    for text in ["예약 목록", "예약자 이름 검색", "검색", "검색 결과가 없습니다.", "no_results"]:
        assert text in page
    for text in ["예약자 이름", "회의실", "날짜", "시작 시각", "끝 시각"]:
        assert text in table
    assert "getReservations" in page


def test_AC_002_02_scr002_empty_query_and_failure_handling():
    page = read("pages/ReservationSearchPage.jsx")
    api = read("api.js")
    # 빈 검색어는 booker_name 쿼리 없이 전체 목록을 요청
    assert "booker_name" in api and "trim()" in api
    assert "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요." in page


# ---- SCR-003 (AC-003-01, AC-003-02) ----
def test_AC_003_01_scr003_elements_and_no_client_sort():
    page = read("pages/ReservationSortedListPage.jsx")
    table = read("components/ReservationTable.jsx")
    assert "<h1>예약 목록</h1>" in page
    assert "ReservationTable" in page and "getReservations" in page
    for name in ["pages/ReservationSortedListPage.jsx", "components/ReservationTable.jsx",
                 "pages/ReservationSearchPage.jsx"]:
        src = read(name)
        assert ".sort(" not in src and ".reverse(" not in src
    assert "예약자 이름" in table


def test_AC_003_02_scr003_shows_error_notice_on_failure():
    page = read("pages/ReservationSortedListPage.jsx")
    assert "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요." in page
    app = read("App.jsx")
    assert "ReservationSortedListPage" in app
