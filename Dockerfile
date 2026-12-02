# syntax=docker/dockerfile:1
# ↑ Tells Docker which Dockerfile syntax version to use.
#   Needed for features like RUN --mount (cache/bind mounts) below.

# ─────────────────────────────────────────────────────────────
# Base image
# ─────────────────────────────────────────────────────────────
# ARG = a build-time variable (exists only while building the image).
# Matches the Python version used locally on Windows (3.11.9).
ARG PYTHON_VERSION=3.11.9

# Start from the official Python image, "slim" variant = smaller Debian
# with only what's needed to run Python. "AS base" names this stage
# (useful later if the file grows into a multi-stage build).
FROM python:${PYTHON_VERSION}-slim AS base

# ─────────────────────────────────────────────────────────────
# Python behaviour inside the container
# ─────────────────────────────────────────────────────────────
# ENV = environment variable that exists while building AND at runtime.
# Don't write .pyc bytecode files (useless inside an image, just clutter).
ENV PYTHONDONTWRITEBYTECODE=1
# Don't buffer stdout/stderr → print() and logs appear immediately in
# `docker logs`, and nothing is lost if the app crashes.
ENV PYTHONUNBUFFERED=1

# All following commands run inside /app (created if it doesn't exist).
# This is where the project code will live in the container.
WORKDIR /app

# ─────────────────────────────────────────────────────────────
# Non-root user (security best practice)
# ─────────────────────────────────────────────────────────────
# By default containers run as root. If the app were ever compromised,
# root inside the container is more dangerous. So we create a normal
# user with no password, no login shell and no home directory.
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser

# ─────────────────────────────────────────────────────────────
# Dependencies (installed BEFORE copying the code — on purpose)
# ─────────────────────────────────────────────────────────────
# Docker builds images in LAYERS and caches each one. If this step comes
# before COPY . ., then changing your Python code does NOT reinstall
# packages — only a change to requirements.txt does. Much faster rebuilds.
#
# --mount=type=cache  → keeps pip's download cache between builds
#                       (not stored in the final image).
# --mount=type=bind   → makes requirements.txt available just for this
#                       step, without copying it into a layer.
#
# Only requirements.txt (runtime deps) — test tools live in
# requirements-dev.txt and are NOT installed in the image.
RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=bind,source=requirements.txt,target=requirements.txt \
    python -m pip install -r requirements.txt

# From here on, commands (and the running app) use the non-root user.
USER appuser

# ─────────────────────────────────────────────────────────────
# Application code
# ─────────────────────────────────────────────────────────────
# Copy the project folder (build context) into /app.
# What gets EXCLUDED (.venv, __pycache__, .git, ...) is decided by
# .dockerignore — keep that file up to date!
COPY . .

# Documents the port the app listens on. It does NOT publish it —
# publishing (host:container mapping) happens in compose.yaml or
# with `docker run -p 8000:8000`.
EXPOSE 8000

# ─────────────────────────────────────────────────────────────
# Start command
# ─────────────────────────────────────────────────────────────
# Exec form (JSON list) → uvicorn runs as the main process (PID 1) and
# receives stop signals directly, so `docker stop` / Ctrl+C shut it down
# cleanly. (Shell form — a plain string — would wrap it in /bin/sh, which
# swallows the signals and makes shutdown hang ~10 s.)
#
# ticket_app.main:app → module ticket_app/main.py, object `app`
#                       (same as running uvicorn locally).
# --host 0.0.0.0      → listen on all interfaces. The default 127.0.0.1
#                       would only accept connections from INSIDE the
#                       container, so the published port couldn't reach it.
# --port 8000         → must match EXPOSE and the port mapping in compose.
CMD ["uvicorn", "ticket_app.main:app", "--host", "0.0.0.0", "--port", "8000"]