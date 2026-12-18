# One container: the built website plus the API that serves it.

FROM node:24-slim AS site
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npx tsc -b && npx vite build

FROM python:3.12-slim
# Speech model size: tiny, base or small. Bigger is more accurate and needs more memory.
# These defaults fit a server with 0.5 GB of memory: the base model, one CPU thread, and
# audio transcribed in 30-second pieces so memory stays flat however long the recording is.
# Measured: about 390 MB at peak on a 17-minute video. "small" needs a server with 2 GB or more.
ARG WHISPER_MODEL=base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/opt/models \
    WHISPER_MODEL=${WHISPER_MODEL} \
    WHISPER_THREADS=1 \
    WHISPER_PIECE_SECONDS=30 \
    SITE_DIR=/app/site \
    UPLOAD_DIR=/data/uploads

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/backend
COPY backend/requirements-deploy.txt ./
RUN pip install --no-cache-dir -r requirements-deploy.txt

# Download the speech model while building, so the server never waits for it.
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-${WHISPER_MODEL}')"

COPY backend/ ./
COPY ml/artifacts/ /app/ml/artifacts/
COPY --from=site /site/dist /app/site

# Bring the database up to date, then start the app on the port the host gives us.
# The host's proxy passes the visitor's address in a header; --proxy-headers reads it.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
