# Pinned to the Debian bookworm variant after local Docker Desktop showed
# corrupted shared-library failures while building from python:3.12-slim.
FROM python:3.12-bookworm

WORKDIR /app

RUN python -m pip install --no-cache-dir --upgrade pip

COPY packages/property_core /app/packages/property_core
COPY apps/api /app/apps/api
RUN python -m pip install --no-cache-dir -e /app/packages/property_core /app/apps/api

WORKDIR /app/apps/api
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
