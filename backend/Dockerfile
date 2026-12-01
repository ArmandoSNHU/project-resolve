FROM python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY backend/resolve ./resolve
COPY backend/migrations ./migrations
RUN useradd --uid 10001 --create-home resolve
USER resolve
CMD ["uvicorn", "resolve.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

FROM base AS test
USER root
COPY backend/requirements-dev.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements-dev.lock
COPY backend/tests ./tests
COPY docs/API.md ./docs/API.md
USER resolve
CMD ["python", "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"]
