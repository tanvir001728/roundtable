FROM python:3.12-slim AS app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir "uv>=0.11,<0.12"
RUN useradd --create-home app

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .

USER app
EXPOSE 8000
CMD ["sh", "docker-entrypoint.sh"]

FROM app AS test
USER root
RUN uv sync --frozen --no-install-project
ENV PYTEST_ADDOPTS="-p no:cacheprovider"
USER app
CMD ["pytest", "-q"]
