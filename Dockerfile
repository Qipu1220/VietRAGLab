# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.12.12 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    HF_HOME=/cache/huggingface \
    TOKENIZERS_PARALLELISM=false \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src/ src/
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=docker/wheels,target=/wheels \
    uv venv .venv --python /usr/local/bin/python3 \
    && if ls /wheels/torch-2.7.1+cpu-*.whl >/dev/null 2>&1; then \
         uv pip install --python .venv/bin/python --no-index --find-links /wheels 'torch==2.7.1+cpu'; \
       fi \
    && uv sync --frozen --extra all --no-dev --no-editable
COPY eval/scripts/ eval/scripts/
COPY tests/ tests/
COPY eval/configs/ eval/configs/
RUN mkdir -p /app/eval/datasets /app/eval/outputs /app/secrets /cache/huggingface
CMD ["python", "-m", "vietraglab.cli", "--help"]
