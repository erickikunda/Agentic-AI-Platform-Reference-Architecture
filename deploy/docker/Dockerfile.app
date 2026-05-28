# Multi-stage, slim image shared by API and worker (same code, different command)
FROM python:3.12-slim AS base
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app ./app
# API:    uvicorn app.api.main:app
# Worker: python -m app.workers.runner
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
