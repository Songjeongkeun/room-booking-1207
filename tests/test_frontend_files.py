"""프론트엔드 소스 정적 검사(SCR-001, SCR-004): 화면 계획의 문구와 필수 요소가 있는지 확인한다."""
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


def read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def test_AC_001_01_reservation_page_shows_rooms_and_result():
    page = read("components/ReservationPage.jsx")
    for text in [
        "회의실 예약",
        "회의실 선택",
        "날짜",
        "시작 시각",
        "끝 시각",
        "예약하기",
        "reservation-result",
        "createReservation",
        "setResult(res.data)",
    ]:
        assert text in page, text
    rooms = read("components/RoomListView.jsx")
    assert "room.name" in rooms and "room.capacity" in rooms and "회의실 목록" in rooms
    assert "/api/rooms" in read("api.js")
    assert "/api/reservations" in read("api.js")


def test_AC_001_02_button_enabled_only_when_required_selected_and_conflict_message():
    page = read("components/ReservationPage.jsx")
    assert "roomId && date && startTime && endTime" in page
    assert "disabled={!canSubmit}" in page
    assert "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다." in page
    assert "reservation_conflict" in page
    assert "res.status === 409" in page


def test_AC_004_01_blank_name_disables_button_and_shows_notice():
    page = read("components/ReservationPage.jsx")
    field = read("components/BookerNameField.jsx")
    assert "isBookerNameValid(bookerName)" in page
    assert "BookerNameField" in page
    assert "이름을 입력해 주세요" in field
    assert ".trim().length > 0" in field
    assert "예약자 이름" in field
    assert "showHint" in field


def test_AC_004_02_name_trimmed_before_request_and_server_message_shown():
    page = read("components/ReservationPage.jsx")
    assert "booker_name: bookerName.trim()" in page
    # 서버 오류 안내(422 등)를 화면에 표시
    assert "res.data.detail" in page
    assert 'role="alert"' in page
