# Shared tested dependency set, independent runtime targets. Decoder exists only in media-worker.
FROM python:3.12.12-slim-bookworm AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY services/requirements.lock /app/requirements.lock
RUN pip install --timeout 120 --retries 5 --require-hashes -r requirements.lock \
    && groupadd --gid 10001 fravli \
    && useradd --uid 10001 --gid fravli --create-home fravli
USER fravli
EXPOSE 8000

FROM dependencies AS base
COPY services/fravli /app/fravli

FROM base AS api
CMD ["uvicorn","fravli.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]
FROM base AS orchestrator
CMD ["uvicorn","fravli.orchestrator:app","--host","0.0.0.0","--port","8000","--no-access-log"]
FROM base AS ai-gateway
CMD ["uvicorn","fravli.ai_gateway:app","--host","0.0.0.0","--port","8000","--no-access-log"]
FROM base AS media-store
USER root
RUN mkdir -p /data/media && chown fravli:fravli /data/media
USER fravli
CMD ["uvicorn","fravli.media_store:app","--host","0.0.0.0","--port","8000","--no-access-log"]
FROM base AS review-worker
CMD ["python","-m","fravli.worker","review"]
FROM dependencies AS media-worker
USER root
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY services/fravli /app/fravli
USER fravli
CMD ["python","-m","fravli.worker","media"]
FROM base AS migrate
COPY migrations /app/migrations
CMD ["python","-m","fravli.migrate"]

FROM base AS evals
COPY tools /app/tools
CMD ["python","-m","tools.evals"]
