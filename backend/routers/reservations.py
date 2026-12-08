"""예약 생성(FEAT-001/004), 예약 목록 조회·예약자 이름 검색(FEAT-002)·정렬(FEAT-003) API."""
import os
from datetime import datetime
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .. import db
from ..schemas import (
    MSG_CONFLICT,
    MSG_END_BEFORE_START,
    MSG_LIST_FAILED,
    MSG_NAME_REQUIRED,
    MSG_PAST,
    MSG_REQUIRED,
    MSG_ROOM_NOT_FOUND,
    MSG_SAVE_FAILED,
    ReservationIn,
)

router = APIRouter()

# main에서 import하는 이름(하위 호환)
__all__ = ["router", "MSG_REQUIRED"]


def _env_true(name: str) -> bool:
    return os.environ.get(name, "false").lower() in ("1", "true", "yes")


def reject_past_enabled() -> bool:
    # TODO(결정 필요): 지난 일시 예약 허용 여부. 명세 제안은 '거부(422)'이나 미확정이므로
    # REJECT_PAST_RESERVATIONS=true 로 켤 수 있게 두고 기본값은 허용.
    return _env_true("REJECT_PAST_RESERVATIONS")


def require_booker_name() -> bool:
    # TODO(결정 필요): 예약자 이름 필수 여부. REQUIRE_BOOKER_NAME=true 면 누락도 422.
    return _env_true("REQUIRE_BOOKER_NAME")


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": message})


@router.post("/api/reservations", status_code=201)
def post_reservation(body: ReservationIn):
    if body.booker_name is None and require_booker_name():
        return error(422, MSG_NAME_REQUIRED)
    # TODO(결정 필요): 끝 시각 <= 시작 시각은 제안대로 422로 거부
    if body.end_time <= body.start_time:
        return error(422, MSG_END_BEFORE_START)
    if reject_past_enabled():
        start_dt = datetime.strptime(f"{body.date} {body.start_time}", "%Y-%m-%d %H:%M")
        if start_dt < datetime.now():
            return error(422, MSG_PAST)
    try:
        saved = db.create_reservation(
            body.room_id, body.date, body.start_time, body.end_time, body.booker_name
        )
    except db.RoomNotFound:
        return error(404, MSG_ROOM_NOT_FOUND)
    except db.ReservationConflict:
        return error(409, MSG_CONFLICT)
    except Exception:
        return error(500, MSG_SAVE_FAILED)
    return JSONResponse(status_code=201, content=saved)


@router.get("/api/reservations")
def get_reservations(booker_name: Optional[str] = None):
    """booker_name이 비어 있거나 없으면 전체 목록. 항상 날짜→시작 시각 오름차순."""
    try:
        return db.list_reservations(booker_name)
    except Exception:
        return error(500, MSG_LIST_FAILED)
