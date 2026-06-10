# Pinned to the Debian bookworm variant after local Docker Desktop showed
# corrupted shared-library failures while building from python:3.12-slim.
FROM python:3.12-bookworm

WORKDIR /app

COPY apps/worker /app/apps/worker
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir /app/apps/worker

WORKDIR /app/apps/worker
CMD ["python", "-m", "worker.main"]
