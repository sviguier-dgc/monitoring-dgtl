FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Configure uv to use copy mode, compile bytecode, and set a specific venv path
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

COPY pyproject.toml uv.lock ./

# Use uv sync to install dependencies based on the lockfile
RUN uv sync --frozen --no-install-project --no-dev

FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && curl -fsSL https://deb.nodesource.com/setup_24.x | bash - \
    && apt-get install -y nodejs \
    && apt-get purge -y curl \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

# Best practice: Don't run as root
RUN useradd -m appuser

WORKDIR /app

# Copy the virtual environment from the builder stage
COPY --from=builder /opt/venv /opt/venv

ENV PATH="/opt/venv/bin:/usr/local/bin:/usr/bin:/bin:$PATH" \
    PYTHONPATH=/app

# Pre install @google-cloud/observability-mcp globally
RUN npm install -g @google-cloud/observability-mcp

RUN mkdir -p /usr/lib/node_modules && chmod -R 755 /usr/lib/node_modules

USER appuser

RUN mkdir -p /home/appuser/.npm

COPY --chown=appuser:appuser monitor ./monitor
COPY --chown=appuser:appuser docs ./docs
COPY --chown=appuser:appuser main.py .

# Use exec form to ensure uvicorn receives OS signals properly
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]

