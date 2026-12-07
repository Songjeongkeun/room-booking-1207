"""예약 생성(FEAT-001), 예약 목록 조회·예약자 이름 검색(FEAT-002) API."""
import os
import re
from datetime import datetime
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .. import db

router = APIRouter()

MSG_CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
MSG_REQUIRED = "필수 항목을 모두 입력해 주세요."
MSG_ROOM_NOT_FOUND = "존재하지 않는 회의실입니다."
MSG_SAVE_FAILED = "예약을 저장하지 못했습니다. 다시 시도해 주세요."
MSG_LIST_FAILED = "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요."
# TODO(결정 필요): 아래 두 문구는 기술 명세에 정의되지 않아 임시 문구를 사용함
MSG_END_BEFORE_START = "끝 시각은 시작 시각보다 늦어야 합니다."
MSG_PAST = "지난 일시에는 예약할 수 없습니다."

TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def reject_past_enabled() -> bool:
    # TODO(결정 필요): 지난 일시 예약 허용 여부. 명세 제안은 '거부(422)'이나 미확정이므로
    # 환경변수 REJECT_PAST_RESERVATIONS=true 로 켤 수 있게 두고 기본값은 허용.
    return os.environ.get("REJECT_PAST_RESERVATIONS", "false").lower() in ("1", "true", "yes")


class ReservationIn(BaseModel):
    room_id: Optional[int] = None
    date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    # 선택 항목: 입력 경로·필수 여부는 미확정(TODO(결정 필요))
    booker_name: Optional[str] = None


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": message})


@router.post("/api/reservations", status_code=201)
def post_reservation(body: ReservationIn):
    date = (body.date or "").strip()
    start = (body.start_time or "").strip()
    end = (body.end_time or "").strip()
    if body.room_id is None or not date or not start or not end:
        return error(422, MSG_REQUIRED)
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return error(422, MSG_REQUIRED)
    if not TIME_RE.match(start) or not TIME_RE.match(end):
        return error(422, MSG_REQUIRED)
    if end <= start:
        return error(422, MSG_END_BEFORE_START)
    if reject_past_enabled():
        if datetime.strptime(f"{date} {start}", "%Y-%m-%d %H:%M") < datetime.now():
            return error(422, MSG_PAST)
    try:
        return db.create_reservation(body.room_id, date, start, end, body.booker_name)
    except db.RoomNotFound:
        return error(404, MSG_ROOM_NOT_FOUND)
    except db.ReservationConflict:
        return error(409, MSG_CONFLICT)
    except Exception:
        return error(500, MSG_SAVE_FAILED)


@router.get("/api/reservations")
def get_reservations(booker_name: Optional[str] = None):
    try:
        return db.list_reservations(booker_name)
    except Exception:
        return error(500, MSG_LIST_FAILED)
