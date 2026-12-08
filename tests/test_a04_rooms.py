import sqlite3


def test_AC_001_01_room_list_returns_name_and_capacity(client, tmp_path):
    # 회의실 목록 조회 API 호출
    response = client.get("/api/rooms")
    assert response.status_code == 200
    rooms = response.json()

    # 목록 형태와 최소 1건 이상(시드 데이터) 확인
    assert isinstance(rooms, list)
    assert len(rooms) >= 1

    # 각 회의실은 id, 이름, 수용 인원을 갖는다
    for room in rooms:
        assert set(room.keys()) == {"id", "name", "capacity"}
        assert isinstance(room["id"], int)
        assert isinstance(room["name"], str) and room["name"].strip() != ""
        assert isinstance(room["capacity"], int) and room["capacity"] >= 1

    # 회의실 이름은 중복되지 않는다
    names = [room["name"] for room in rooms]
    assert len(names) == len(set(names))

    # 응답 내용이 실제로 저장된 데이터(SQLite)와 일치한다
    conn = sqlite3.connect(str(tmp_path / "test.db"))
    try:
        stored = conn.execute(
            "SELECT id, name, capacity FROM meeting_room ORDER BY id"
        ).fetchall()
    finally:
        conn.close()
    assert [(r["id"], r["name"], r["capacity"]) for r in rooms] == [
        (row[0], row[1], row[2]) for row in stored
    ]

    # 같은 서버에서 화면도 제공되어 목록을 표시할 수 있다
    page = client.get("/")
    assert page.status_code == 200
    assert 'id="root"' in page.text
