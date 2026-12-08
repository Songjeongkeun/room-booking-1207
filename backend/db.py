"""SQLite 저장소: 회의실/예약 테이블, 시드, 겹침 검사 + 저장(단일 트랜잭션), 예약 목록 조회·검색·정렬."""
import os
import sqlite3
from datetime import datetime, timezone
from typing import Optional

DEFAULT_DB_PATH = "reservations.db"

# 회의실 초기 데이터(관리 기능은 이번 범위에 없음)
SEED_ROOMS = [
    ("회의실 A", 4),
    ("회의실 B", 8),
    ("대회의실", 20),
]


class RoomNotFound(Exception):
    pass


class ReservationConflict(Exception):
    pass


def get_db_path() -> str:
    return os.environ.get("DB_PATH", DEFAULT_DB_PATH)


def connect() -> sqlite3.Connection:
    # isolation_level=None: 트랜잭션을 직접 제어(BEGIN IMMEDIATE)
    conn = sqlite3.connect(get_db_path(), timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS meeting_room (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                capacity INTEGER NOT NULL CHECK (capacity >= 1)
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS reservation (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL REFERENCES meeting_room(id),
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                booker_name TEXT,
                created_at TEXT NOT NULL
            )"""
        )
        # 이전 버전 DB(booker_name 없음) 호환
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(reservation)").fetchall()]
        if "booker_name" not in cols:
            conn.execute("ALTER TABLE reservation ADD COLUMN booker_name TEXT")
        # 날짜·시작 시각 정렬 조회용 인덱스
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_reservation_date_start ON reservation (date, start_time)"
        )
        count = conn.execute("SELECT COUNT(*) FROM meeting_room").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT OR IGNORE INTO meeting_room (name, capacity) VALUES (?, ?)",
                SEED_ROOMS,
            )
    finally:
        conn.close()


def list_rooms() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, name, capacity FROM meeting_room ORDER BY id"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_reservation(
    room_id: int,
    date: str,
    start_time: str,
    end_time: str,
    booker_name: Optional[str] = None,
) -> dict:
    """겹침 검사와 INSERT를 하나의 트랜잭션으로 처리한다.

    겹침 판정: 기존.start < 신규.end AND 신규.start < 기존.end (맞닿으면 겹침 아님)
    예약자 이름은 앞뒤 공백을 제거한 값으로 저장한다.
    """
    booker = (booker_name or "").strip() or None
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")  # 쓰기 잠금
        try:
            room = conn.execute(
                "SELECT id FROM meeting_room WHERE id = ?", (room_id,)
            ).fetchone()
            if room is None:
                raise RoomNotFound()
            clash = conn.execute(
                """SELECT 1 FROM reservation
                   WHERE room_id = ? AND date = ?
                     AND start_time < ? AND ? < end_time
                   LIMIT 1""",
                (room_id, date, end_time, start_time),
            ).fetchone()
            if clash is not None:
                raise ReservationConflict()
            cur = conn.execute(
                """INSERT INTO reservation
                   (room_id, date, start_time, end_time, booker_name, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    room_id,
                    date,
                    start_time,
                    end_time,
                    booker,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            new_id = cur.lastrowid
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        return {
            "id": new_id,
            "room_id": room_id,
            "date": date,
            "start_time": start_time,
            "end_time": end_time,
            "booker_name": booker,
        }
    finally:
        conn.close()


def list_reservations(booker_name: Optional[str] = None) -> list[dict]:
    """예약 목록(읽기 전용).

    - booker_name이 비어 있지 않으면 앞뒤 공백 제거 후 예약자 이름이 완전 일치하는 예약만 반환
    - 항상 date, start_time 오름차순(동순위는 end_time, id)으로 정렬

    TODO(결정 필요): 부분 일치/대소문자 무시 여부는 미확정. 현재는 완전 일치(대소문자 구분).
    """
    name = (booker_name or "").strip()
    sql = """SELECT r.id, r.room_id, m.name AS room_name, r.date, r.start_time,
                    r.end_time, r.booker_name
             FROM reservation r JOIN meeting_room m ON m.id = r.room_id"""
    params: tuple = ()
    if name:
        sql += " WHERE r.booker_name = ?"
        params = (name,)
    sql += " ORDER BY r.date, r.start_time, r.end_time, r.id"
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def count_reservations() -> int:
    conn = connect()
    try:
        return conn.execute("SELECT COUNT(*) FROM reservation").fetchone()[0]
    finally:
        conn.close()
