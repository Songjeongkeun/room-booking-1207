# 1단계: React 화면 빌드
FROM node:20-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# 2단계: FastAPI 서버 + 빌드된 화면
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY --from=frontend-build /frontend/dist ./frontend/dist

ARG GIT_SHA=unknown
ENV GIT_SHA=${GIT_SHA}
ENV DB_PATH=/app/data/reservations.db
ENV STATIC_DIR=/app/frontend/dist
RUN mkdir -p /app/data

EXPOSE 8000
CMD ["python", "-m", "backend.main"]
