# Dockerfile
#
# DESIGN DECISIONS:
#
# 1. Multi-stage build: `builder` stage installs deps, `final` stage runs app.
#    - Builder has build tools (gcc, etc.) needed to compile some packages
#    - Final image copies only the installed packages — no build tools
#    - Result: smaller, more secure production image
#
# 2. Python 3.12-slim: minimal base image (no GUI tools, no apt extras)
#    - Reduces attack surface and image size
#
# 3. Non-root user (`appuser`): running as root in a container is a
#    security anti-pattern. If the app is compromised, the attacker
#    doesn't get root on the host.
#
# 4. HEALTHCHECK: Docker and orchestrators (Kubernetes) use this to know
#    when the container is ready and whether it's still alive.

# ─────────────────────────────────────────────
# Stage 1: Build
# ─────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /install

COPY requirements.txt .

RUN pip install --upgrade pip && \
    pip install --prefix=/install/packages --no-cache-dir -r requirements.txt


# ─────────────────────────────────────────────
# Stage 2: Runtime
# ─────────────────────────────────────────────
FROM python:3.12-slim AS final

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install/packages /usr/local

# Copy application code
COPY app/ ./app/

# Set ownership
RUN chown -R appuser:appuser /app

USER appuser

# SQLite database will be stored in a volume-mounted directory
ENV DATABASE_URL=sqlite:////data/event_registration.db

EXPOSE 8000

# Health check using the /health endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
