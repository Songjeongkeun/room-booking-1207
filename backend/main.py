"""FastAPI 앱: 회의실 목록/예약 API, health/version, React 빌드 정적 제공."""
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db

MSG_CONFLICT = "이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다."
MSG_REQUIRED = "필수 항목을 모두 입력해 주세요."
MSG_ROOM_NOT_FOUND = "존재하지 않는 회의실입니다."
MSG_SAVE_FAILED = "예약을 저장하지 못했습니다. 다시 시도해 주세요."
MSG_ROOMS_FAILED = "회의실 목록을 불러오지 못했습니다."
# TODO(결정 필요): 아래 두 문구는 기술 명세에 정의되지 않아 임시 문구를 사용함
MSG_END_BEFORE_START = "끝 시각은 시작 시각보다 늦어야 합니다."
MSG_PAST = "지난 일시에는 예약할 수 없습니다."

TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STATIC_DIR = ROOT_DIR / "frontend" / "dist"


def reject_past_enabled() -> bool:
    # TODO(결정 필요): 지난 일시 예약 허용 여부. 명세 제안은 '거부(422)'이나 미확정이므로
    # 환경변수 REJECT_PAST_RESERVATIONS=true 로 켤 수 있게 두고 기본값은 허용.
    return os.environ.get("REJECT_PAST_RESERVATIONS", "false").lower() in ("1", "true", "yes")


class ReservationIn(BaseModel):
    room_id: int
    date: str
    start_time: str
    end_time: str


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": message})


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db.init_db()
        yield

    app = FastAPI(title="회의실 예약 서비스", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return _error(422, MSG_REQUIRED)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/version")
    def version():
        return {"sha": os.environ.get("GIT_SHA", "unknown")}

    @app.get("/api/rooms")
    def get_rooms():
        try:
            return db.list_rooms()
        except Exception:
            return _error(500, MSG_ROOMS_FAILED)

    @app.post("/api/reservations", status_code=201)
    def post_reservation(body: ReservationIn):
        date = body.date.strip()
        start = body.start_time.strip()
        end = body.end_time.strip()
        if not date or not start or not end:
            return _error(422, MSG_REQUIRED)
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return _error(422, MSG_REQUIRED)
        if not TIME_RE.match(start) or not TIME_RE.match(end):
            return _error(422, MSG_REQUIRED)
        if end <= start:
            return _error(422, MSG_END_BEFORE_START)
        if reject_past_enabled():
            if datetime.strptime(f"{date} {start}", "%Y-%m-%d %H:%M") < datetime.now():
                return _error(422, MSG_PAST)
        try:
            return db.create_reservation(body.room_id, date, start, end)
        except db.RoomNotFound:
            return _error(404, MSG_ROOM_NOT_FOUND)
        except db.ReservationConflict:
            return _error(409, MSG_CONFLICT)
        except Exception:
            return _error(500, MSG_SAVE_FAILED)

    # --- 화면(React 빌드 결과) 정적 제공 ---
    static_dir = Path(os.environ.get("STATIC_DIR", str(DEFAULT_STATIC_DIR)))
    index_file = static_dir / "index.html"
    assets_dir = static_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/", include_in_schema=False)
    def index():
        if index_file.is_file():
            return FileResponse(index_file)
        return HTMLResponse(
            "<h1>화면 빌드가 없습니다.</h1><p>frontend에서 npm run build를 실행하세요.</p>",
            status_code=503,
        )

    @app.get("/{filename}", include_in_schema=False)
    def root_file(filename: str):
        # favicon 등 빌드 결과 루트의 정적 파일
        candidate = (static_dir / filename).resolve()
        if (
            candidate.is_file()
            and candidate.parent == static_dir.resolve()
            and filename != "index.html"
        ):
            return FileResponse(candidate)
        return _error(404, "Not Found")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    print(f"서버 시작: http://localhost:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
