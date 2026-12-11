FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 FRONTEND_DIST=/srv/frontend/dist
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 trustgate
COPY backend/ ./
COPY scripts/serve.py /srv/scripts/serve.py
COPY --from=frontend /build/dist /srv/frontend/dist
USER trustgate
EXPOSE 8000
CMD ["python", "/srv/scripts/serve.py"]
