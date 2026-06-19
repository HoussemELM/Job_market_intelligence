# =============================================================
#  DZ.IT - FastAPI backend image
#  Multi-stage NOT needed here because we only ship the API +
#  precomputed data; scrapers run on the host. If you ever
#  bake Playwright/Chromium into this image, switch to
#  python:3.11 (not -slim) and add `playwright install --with-deps`.
# =============================================================

FROM python:3.11-slim AS runtime

# ── Image metadata (visible via `docker inspect`) ────────────
LABEL org.opencontainers.image.title="dz-it-jobs-backend" \
      org.opencontainers.image.description="Algerian IT Jobs API + RAG chatbot" \
      org.opencontainers.image.source="https://github.com/your-org/dz-it-jobs"

# ── System config ────────────────────────────────────────────
# Prevent Python from writing .pyc files inside the container,
# unbuffered stdout so `docker logs` streams in real time,
# pip stays in non-interactive mode.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# ── Minimal OS deps ──────────────────────────────────────────
# `curl` is here for the HEALTHCHECK below; everything else
# Python needs is provided by the base image.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

# ── Non-root user (security best practice) ───────────────────
# Running as PID 1 root inside a container is a known anti-
# pattern. We create an unprivileged user and `chown` the
# workdir so file writes (RAG index manifest, etc.) succeed.
RUN useradd --create-home --shell /bin/bash --uid 1000 app

WORKDIR /app

# ── Python deps ──────────────────────────────────────────────
# We copy requirements.txt FIRST and install BEFORE copying
# the source. This is the key Docker caching trick: when only
# your source changes (no requirement.txt edits), the deps
# layer is reused and the build skips the slow pip install.
COPY --chown=app:app backend/requirements.txt /app/requirements.txt
RUN pip install --upgrade pip \
 && pip install -r /app/requirements.txt

# ── App source ───────────────────────────────────────────────
# Backend code (main.py, routers/, schemas/, services/).
COPY --chown=app:app backend/   /app/

# Read-only application data. We mount `data/` from the host
# in docker-compose; if you ever ship a self-contained image,
# uncomment the next line to bake the dataset in.
# COPY --chown=app:app data/      /app/data/

# Switch to the unprivileged user from here on.
USER app

# Default LLM backend is rules — falls back gracefully when
# the Ollama service isn't reachable. Override at runtime with
# `-e LLM_BACKEND=ollama` once Ollama is up.
ENV LLM_BACKEND=rule \
    OLLAMA_BASE_URL=http://host.docker.internal:11434 \
    OLLAMA_MODEL=qwen2.5:7b \
    EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 \
    ALLOWED_ORIGINS=http://localhost:5173,http://localhost \
    PORT=8000

EXPOSE 8000

# ── Healthcheck ──────────────────────────────────────────────
# Docker pings /api/health every 30s. If it fails 3× in a row
# the container is marked unhealthy and dependent services
# (frontend) won't be started by docker-compose `depends_on`
# with `condition: service_healthy`.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://localhost:8000/api/health || exit 1

# ── Entrypoint ───────────────────────────────────────────────
# `--proxy-headers` makes uvicorn trust X-Forwarded-* set by
# any upstream proxy (nginx in front-end image, or a cloud LB).
CMD ["uvicorn", "main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips=*"]
