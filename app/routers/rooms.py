"""회의실 목록 조회 API (FEAT-001)."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .. import db

router = APIRouter()

MSG_ROOMS_FAILED = "회의실 목록을 불러오지 못했습니다."


@router.get("/api/rooms")
def get_rooms():
    try:
        return db.list_rooms()
    except Exception:
        return JSONResponse(status_code=500, content={"detail": MSG_ROOMS_FAILED})
