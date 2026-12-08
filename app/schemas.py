"""예약 요청/응답 모델. 형식 오류·누락은 main의 핸들러에서 422 안내 문구로 변환된다."""
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator

TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class ReservationIn(BaseModel):
    room_id: int
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    # 선택 항목. TODO(결정 필요): 예약자 이름 입력 경로·필수 여부는 기획에서 미확정.
    booker_name: Optional[str] = None

    @field_validator("date")
    @classmethod
    def _check_date(cls, v: str) -> str:
        v = v.strip()
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("date format")
        datetime.strptime(v, "%Y-%m-%d")  # 잘못된 날짜면 ValueError
        return v

    @field_validator("start_time", "end_time")
    @classmethod
    def _check_time(cls, v: str) -> str:
        v = v.strip()
        if not TIME_RE.match(v):
            raise ValueError("time format")
        return v


class ReservationOut(BaseModel):
    id: int
    room_id: int
    date: str
    start_time: str
    end_time: str
