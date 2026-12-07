# 회의실 예약 서비스

## 프로젝트 개요
사내 직원이 회의실 목록(이름, 수용 인원)을 보고, 회의실·날짜·시작 시각·끝 시각을 골라 예약하는 웹 서비스입니다.
같은 회의실의 같은 시간대에 이미 예약이 있으면 예약되지 않고 안내 문구가 보입니다.
예약 목록은 날짜 → 시작 시각 오름차순으로 정렬되어 보이며, 예약자 이름으로 검색할 수 있습니다.

## 구현한 기능
- FEAT-001 회의실 예약 서비스 요구사항
  - 회의실 목록 보기 (`GET /api/rooms`)
  - 회의실 예약하기 (`POST /api/reservations`; 겹침 409, 필수값 누락·형식 오류 422, 없는 회의실 404)
  - `GET /health`, `GET /version`
- FEAT-002 예약 목록에서 예약자 이름으로 검색
  - `GET /api/reservations?booker_name=...` (앞뒤 공백 제거 후 완전 일치, 비우면 전체 목록)
- FEAT-003 예약 목록 날짜·시작 시간 정렬
  - 목록과 검색 결과 모두 date, start_time, end_time, id 오름차순 (서버 ORDER BY)

## 기술 스택
- Frontend: React (Vite)
- Backend: FastAPI (Python), SQLite

## 폴더 구조
```
app/
  main.py           FastAPI 앱, health/version, 화면 정적 제공
  db.py             SQLite 저장소 (시드, 겹침 검사+저장 트랜잭션, 목록/검색/정렬)
  schemas.py        요청/응답 모델과 형식 검증
  routers/          rooms.py, reservations.py
frontend/
  src/pages/        ReservationPage(SCR-001), ReservationSearchPage(SCR-002), ReservationSortedListPage(SCR-003)
  src/components/   RoomListView, ReservationTable
tests/              pytest 테스트
Dockerfile          다단계 빌드 (화면 빌드 + 서버)
requirements.txt    Python 패키지
```

## 설치·실행
Docker:
```bash
docker build -t meeting-room .
docker run --rm -p 8000:8000 meeting-room
```

로컬:
```bash
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
python -m app.main
```

접속 주소: http://localhost:8000

## 테스트
```bash
python -m pytest
```

## 환경변수
| 이름 | 설명 |
| --- | --- |
| DB_PATH | SQLite 파일 경로 (없으면 reservations.db) |
| GIT_SHA | `/version`이 돌려주는 값 |
| PORT | 서버 포트 (기본 8000) |
| STATIC_DIR | React 빌드 결과 경로 (기본 frontend/dist) |
| REJECT_PAST_RESERVATIONS | true면 지난 일시 예약을 422로 거부 (기본: 허용, 결정 필요) |
