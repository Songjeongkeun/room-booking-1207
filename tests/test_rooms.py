import sqlite3


def test_AC_001_01_rooms_list_has_name_and_capacity(client):
    r = client.get("/api/rooms")
    assert r.status_code == 200
    rooms = r.json()
    assert len(rooms) >= 1
    for room in rooms:
        assert set(room) == {"id", "name", "capacity"}
        assert isinstance(room["name"], str) and room["name"]
        assert isinstance(room["capacity"], int) and room["capacity"] >= 1


def test_AC_001_01_rooms_empty_returns_empty_array(client, tmp_path):
    conn = sqlite3.connect(str(tmp_path / "test.db"))
    conn.execute("DELETE FROM meeting_room")
    conn.commit()
    conn.close()
    r = client.get("/api/rooms")
    assert r.status_code == 200
    assert r.json() == []
