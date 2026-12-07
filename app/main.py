"""FastAPI 앱: 회의실 목록/예약 API, health/version, React 빌드 정적 제공."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import db
from .routers import reservations, rooms

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STATIC_DIR = ROOT_DIR / "frontend" / "dist"


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db.init_db()
        yield

    app = FastAPI(title="회의실 예약 서비스", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        # 필수값 누락·형식 오류는 저장하지 않고 안내 문구와 함께 422
        return JSONResponse(status_code=422, content={"detail": reservations.MSG_REQUIRED})

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/version")
    def version():
        return {"sha": os.environ.get("GIT_SHA", "unknown")}

    app.include_router(rooms.router)
    app.include_router(reservations.router)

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
        return JSONResponse(status_code=404, content={"detail": "Not Found"})

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    print(f"서버 시작: http://localhost:{port}", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=port)
