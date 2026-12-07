import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"

NO_RESULTS_TEXT = "검색 결과가 없습니다."


def _read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def _book(client, name, room_id=1, date="2030-01-10", start="10:00", end="11:00"):
    body = {"room_id": room_id, "date": date, "start_time": start, "end_time": end}
    if name is not None:
        body["booker_name"] = name
    r = client.post("/api/reservations", json=body)
    assert r.status_code == 201, r.text
    saved = r.json()
    assert saved["id"] >= 1
    return saved


def test_AC_001_01_reservation_page_shows_saved_result(client):
    # 1) 화면이 사용하는 API로 예약을 보내면 201과 저장된 결과가 돌아온다
    rooms = client.get("/api/rooms").json()
    assert rooms, "회의실 시드 데이터가 있어야 한다"
    room = rooms[0]
    payload = {
        "room_id": room["id"],
        "date": "2030-05-20",
        "start_time": "14:00",
        "end_time": "15:30",
    }
    r = client.post("/api/reservations", json=payload)
    assert r.status_code == 201
    saved = r.json()
    assert saved["id"] >= 1
    assert saved["room_id"] == room["id"]
    assert (saved["date"], saved["start_time"], saved["end_time"]) == (
        "2030-05-20",
        "14:00",
        "15:30",
    )

    # 2) 실제로 저장되었는지 목록 조회로 확인
    listed = client.get("/api/reservations").json()
    assert [x["id"] for x in listed] == [saved["id"]]
    assert listed[0]["room_name"] == room["name"]

    # 3) 화면(SCR-001)이 성공 응답을 결과로 보관하고 표시하는지 확인
    page = _read("pages/ReservationPage.jsx")
    api = _read("api.js")
    assert "export function createReservation" in api
    assert '"/api/reservations"' in api and 'method: "POST"' in api
    assert "createReservation(payload)" in page
    # 성공 시 응답 데이터를 결과 상태에 저장
    assert "setResult(res.data)" in page
    # 결과 영역이 렌더링되고 회의실·날짜·시작/끝 시각을 표시
    assert 'data-testid="reservation-result"' in page
    result_block = re.search(
        r'\{result && \((.*?)\)\}', page, flags=re.S
    )
    assert result_block, "결과가 있을 때만 결과 영역을 표시해야 한다"
    block = result_block.group(1)
    for token in ["result.date", "result.start_time", "result.end_time", "resultRoom.name"]:
        assert token in block, f"결과 영역에 {token} 표시가 없다"
    # 결과의 회의실 이름은 회의실 목록에서 room_id로 찾아 표시
    assert "rooms.find((r) => r.id === result.room_id)" in page

    # 4) 화면 표시 규칙대로 만든 문구가 저장 결과와 일치하는지 확인
    room_by_id = {x["id"]: x["name"] for x in rooms}
    shown = (
        f'{room_by_id.get(saved["room_id"], saved["room_id"])} / '
        f'{saved["date"]} / {saved["start_time"]} ~ {saved["end_time"]}'
    )
    assert shown == f'{room["name"]} / 2030-05-20 / 14:00 ~ 15:30'

    # 5) 같은 서버에서 화면이 제공된다
    index = client.get("/")
    assert index.status_code == 200
    assert 'id="root"' in index.text


def test_AC_002_01_search_page_shows_matching_reservations_and_no_results_message(client):
    # 1) 예약이 저장된다 (검색 대상 데이터 준비)
    a = _book(client, "김철수", date="2030-03-01", start="09:00", end="10:00")
    _book(client, "이영희", date="2030-01-01", start="09:00", end="10:00")
    c = _book(client, "김철수", date="2030-01-05", start="15:00", end="16:00")
    _book(client, None, date="2030-01-06", start="09:00", end="10:00")

    all_rows = client.get("/api/reservations")
    assert all_rows.status_code == 200
    assert len(all_rows.json()) == 4

    # 2) 화면이 호출하는 검색 API: 예약자 이름이 일치하는 예약만, 정렬된 순서로 반환
    r = client.get("/api/reservations", params={"booker_name": "김철수"})
    assert r.status_code == 200
    rows = r.json()
    assert [x["id"] for x in rows] == [c["id"], a["id"]]
    assert all(x["booker_name"] == "김철수" for x in rows)
    for x in rows:
        assert x["room_name"]

    # 검색은 데이터를 변경하지 않는다
    assert len(client.get("/api/reservations").json()) == 4

    # 3) 일치하는 예약이 없으면 빈 배열 -> 화면은 no_results 상태
    none = client.get("/api/reservations", params={"booker_name": "없는사람"})
    assert none.status_code == 200
    assert none.json() == []

    # 4) 화면(SCR-002) 구성: 제목, 검색 입력, 검색 버튼
    page = _read("pages/ReservationSearchPage.jsx")
    table = _read("components/ReservationTable.jsx")
    api = _read("api.js")
    app = _read("App.jsx")

    assert "ReservationSearchPage" in app
    assert "<h1>예약 목록</h1>" in page
    assert 'aria-label="예약자 이름 검색"' in page
    assert re.search(r'<button\s+type="submit"\s*>\s*검색\s*</button>', page)

    # 검색 버튼(폼 제출) -> 입력값으로 getReservations 호출 -> booker_name 쿼리로 요청
    assert re.search(r"onSubmit=\{handleSubmit\}", page)
    assert re.search(r"search\(query\)", page)
    assert re.search(r"getReservations\(name\)", page)
    assert "booker_name=${encodeURIComponent(name)}" in api
    assert "/api/reservations" in api

    # 결과가 있으면 표로 보이고, 없으면 no_results 문구가 보인다
    assert re.search(
        r"res\.data\.length\s*===\s*0\s*\?\s*\"no_results\"\s*:\s*\"default\"", page
    )
    assert re.search(
        r'screenState\s*===\s*"no_results"\s*\?[\s\S]*?\{NO_RESULTS_MESSAGE\}[\s\S]*?:\s*\(\s*<ReservationTable\s+reservations=\{reservations\}',
        page,
    )
    assert f'const NO_RESULTS_MESSAGE = "{NO_RESULTS_TEXT}";' in page

    # 표가 표시하는 필드는 검색 API 응답에 실제로 존재해야 화면에 보인다
    for header in ["예약자 이름", "회의실", "날짜", "시작 시각", "끝 시각"]:
        assert f"<th>{header}</th>" in table
    shown_fields = set(re.findall(r"\{r\.(\w+)", table))
    assert {"booker_name", "room_name", "date", "start_time", "end_time"} <= shown_fields
    for x in rows:
        assert shown_fields <= set(x.keys())
    assert "key={r.id}" in table

    # 클라이언트에서 결과를 다시 거르거나 정렬하지 않는다 (서버 결과 그대로 표시)
    assert ".filter(" not in page and ".sort(" not in page
    assert ".filter(" not in table and ".sort(" not in table


def test_AC_003_01_sorted_list_page_shows_server_order(client):
    # 1) 순서가 뒤섞인 예약을 저장한다 (결과가 저장됨)
    _book(client, "가", 1, "2030-02-01", "09:00", "10:00")
    _book(client, "나", 2, "2030-01-10", "14:00", "15:00")
    _book(client, "다", 3, "2030-01-10", "08:00", "09:00")
    _book(client, "라", 1, "2030-01-09", "18:00", "19:00")

    # 2) 화면이 호출하는 목록 API가 날짜 → 시작 시각 오름차순으로 돌려준다
    r = client.get("/api/reservations")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 4
    assert [(x["date"], x["start_time"]) for x in rows] == [
        ("2030-01-09", "18:00"),
        ("2030-01-10", "08:00"),
        ("2030-01-10", "14:00"),
        ("2030-02-01", "09:00"),
    ]
    assert [x["booker_name"] for x in rows] == ["라", "다", "나", "가"]
    for x in rows:
        assert x["room_name"]

    # 3) 화면이 같은 서버에서 제공된다
    page_resp = client.get("/")
    assert page_resp.status_code == 200
    assert 'id="root"' in page_resp.text

    # 4) SCR-003 화면은 서버 응답을 그대로 상태에 넣고 표에 넘긴다 (재정렬 없음)
    page = _read("pages/ReservationSortedListPage.jsx")
    assert "<h1>예약 목록</h1>" in page
    assert 'data-screen="SCR-003"' in page
    assert re.search(r"getReservations\(\s*\"\"\s*\)", page)
    assert "setReservations(res.data)" in page
    assert "<ReservationTable reservations={reservations} />" in page
    for forbidden in (".sort(", ".reverse(", ".filter(", "localeCompare"):
        assert forbidden not in page

    # 5) 표는 받은 배열 순서대로 행을 그리고 날짜·시작 시각 열을 표시한다
    table = _read("components/ReservationTable.jsx")
    assert "reservations.map(" in table
    for forbidden in (".sort(", ".reverse(", ".filter(", "localeCompare"):
        assert forbidden not in table
    for header in ["예약자 이름", "회의실", "날짜", "시작 시각", "끝 시각"]:
        assert f"<th>{header}</th>" in table
    cells = re.findall(r"<td>\{r\.(\w+)", table)
    assert cells == ["booker_name", "room_name", "date", "start_time", "end_time"]

    # 6) 표가 map으로 그리는 행 순서(= 서버 순서)가 날짜·시작 시각 순이다
    rendered = [(x["date"], x["start_time"]) for x in rows]
    assert rendered == sorted(rendered)

    # 7) 앱에서 해당 화면으로 이동할 수 있다
    app = _read("App.jsx")
    assert "ReservationSortedListPage" in app
    assert "예약 목록 날짜·시작 시간 정렬" in app
