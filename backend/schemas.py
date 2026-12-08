"""예약 요청 스키마와 안내 문구.

검증 실패는 main의 RequestValidationError 핸들러가 422 + 안내 문구로 바꾼다.
- booker_name이 공백만이면 '이름을 입력해 주세요'
- 그 밖의 필수값 누락·형식 오류는 '필수 항목을 모두 입력해 주세요.'
"""
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator

MSG_CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
MSG_REQUIRED = "필수 항목을 모두 입력해 주세요."
MSG_NAME_REQUIRED = "이름을 입력해 주세요"
MSG_ROOM_NOT_FOUND = "존재하지 않는 회의실입니다."
MSG_SAVE_FAILED = "예약을 저장하지 못했습니다. 다시 시도해 주세요."
MSG_LIST_FAILED = "예약 목록을 불러오지 못했습니다. 다시 시도해 주세요."
# TODO(결정 필요): 아래 두 문구는 기술 명세에 정의되지 않아 임시 문구를 사용함
MSG_END_BEFORE_START = "끝 시각은 시작 시각보다 늦어야 합니다."
MSG_PAST = "지난 일시에는 예약할 수 없습니다."

NAME_BLANK_MARKER = "BOOKER_NAME_BLANK"
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ReservationIn(BaseModel):
    room_id: int
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    # 값이 전달되면 trim 후 1자 이상이어야 한다(공백만이면 422).
    # TODO(결정 필요): 이름 자체를 필수로 할지는 미확정. 기본은 선택(없으면 null 저장),
    # 환경변수 REQUIRE_BOOKER_NAME=true 로 필수화할 수 있다(화면에서는 항상 필수).
    booker_name: Optional[str] = None

    @field_validator("date")
    @classmethod
    def _check_date(cls, v: str) -> str:
        v = v.strip()
        if not DATE_RE.match(v):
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

    @field_validator("booker_name")
    @classmethod
    def _check_booker_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        if not v:
            raise ValueError(NAME_BLANK_MARKER)
        return v
