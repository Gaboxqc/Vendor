# Vendor's search engine on Render (decision 032). The screens are on Vercel and the data in the
# Gabox API, so the image holds only the engine: no database, no screens.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app/backend
COPY backend/ ./
RUN pip install . && useradd --system --no-create-home vendor
USER vendor
# Render gives the port in PORT.
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-10000}\""]
