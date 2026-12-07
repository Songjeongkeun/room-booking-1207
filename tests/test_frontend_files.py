"""프론트엔드 소스 정적 검사: 화면 계획의 문구와 필수 요소가 있는지 확인한다."""
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


def read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def test_AC_001_01_reservation_page_shows_rooms_and_result():
    page = read("pages/ReservationPage.jsx")
    for text in ["회의실 예약", "회의실 선택", "날짜", "시작 시각", "끝 시각", "예약하기", "reservation-result", "createReservation"]:
        assert text in page
    rooms = read("components/RoomListView.jsx")
    assert "room.name" in rooms and "room.capacity" in rooms
    assert "/api/rooms" in read("api.js")


def test_AC_001_02_button_enabled_only_when_all_selected_and_conflict_message():
    page = read("pages/ReservationPage.jsx")
    assert "roomId && date && startTime && endTime" in page
    assert "disabled={!canSubmit}" in page
    assert "이미 같은 회의실에 해당 시간대 예약이 있어 예약할 수 없습니다." in page
    assert "reservation_conflict" in page


def test_AC_002_01_search_page_elements():
    page = read("pages/ReservationSearchPage.jsx")
    for text in ["예약 목록", "예약자 이름 검색", "검색", "검색 결과가 없습니다.", "no_results"]:
        assert text in page
    assert "booker_name" in read("api.js")


def test_AC_002_02_blank_search_shows_all_and_keeps_list_on_failure():
    page = read("pages/ReservationSearchPage.jsx")
    assert 'search("")' in page  # 처음/빈 검색어는 전체 목록
    assert "직전 목록" in page  # 실패 시 직전 목록 유지
    app = read("App.jsx")
    assert "ReservationSearchPage" in app and "ReservationPage" in app
