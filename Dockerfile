# The Vendor app: one image with the API and the built React screens (decision 003).

# 1. Build the screens.
FROM node:22-slim AS screens
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. The API, which also serves the screens.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    FRONTEND_DIST=/app/screens
WORKDIR /app/backend
COPY backend/ ./
RUN pip install . && useradd --system --no-create-home vendor
COPY --from=screens /frontend/dist /app/screens
USER vendor
# Bring the database up to date, then serve. Render gives the port in PORT.
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-10000}\""]
