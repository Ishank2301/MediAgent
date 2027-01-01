FROM node:24-bookworm-slim AS assets
WORKDIR /client
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
ARG VITE_API_BASE_URL=http://127.0.0.1:8000/api
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:alpine AS frontend
COPY --from=assets /client/dist /usr/share/nginx/html


FROM python:3.12-slim AS wheels
COPY requirements-hosted.txt .
RUN pip wheel --wheel-dir /wheels -r requirements-hosted.txt "uvicorn>=0.34,<1"

FROM python:3.12-slim AS api
RUN useradd --create-home api
WORKDIR /app
RUN --mount=type=bind,from=wheels,source=/wheels,target=/wheels pip install --no-index --no-cache-dir /wheels/*.whl
COPY backend/ backend/
ENV PYTHONDONTWRITEBYTECODE=1
USER api
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
