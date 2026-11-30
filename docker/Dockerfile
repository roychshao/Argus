# syntax=docker/dockerfile:1
# Argus v0.0.3 standalone backend + built dashboard, single container.
# PARTIAL deliverable (sandbox has NO docker daemon): every directive is
# reviewed by reading official docs / arg reasoning — see
# .superpowers/sdd/docker-checklist.md. Build context = REPO ROOT:
#   docker build -f docker/Dockerfile .

# ---- stage 1: build the web dashboard (node 24: vite 6 / react 19 TS) ----
FROM node:24-alpine AS webbuild
WORKDIR /build
# lockfile-first layer for build-cache friendliness (npm ci needs both files)
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build    # == `tsc --noEmit && vite build` -> /build/dist

# ---- stage 2: runtime (python slim; the app itself, not a dev box) ----
FROM python:3.13-slim
# reproducibility + no pip cache + non-root runtime user (docs: create
# system user, chown the volume-mounted /data dir so the sqlite store opens)
RUN useradd --system --create-home --home-dir /var/lib/argus argus
WORKDIR /app
COPY pyproject.toml README.md ./
COPY argus/ ./argus/
# 'pip install .' lands the package in site-packages — the dashboard dir is
# therefore given EXPLICITLY via ARGUS_WEB_DIST (argus/backend.app.web_dist).
RUN pip install --no-cache-dir .
COPY --from=webbuild --chown=argus:argus /build/dist ./web/dist
# ARGUS_DB default is ~/.argus/argus.db — deployments override (CT1 factory)
ENV ARGUS_DB=/data/argus.db \
    ARGUS_DATA=/data \
    ARGUS_WEB_DIST=/app/web/dist
# /data = {argus.db(+sidecars), declared.toml}; created BEFORE VOLUME so an
# anonymous volume inherits the argus:argus ownership (a named/bind mount
# keeps HOST ownership — see docker-checklist.md risk R-D2).
RUN mkdir -p /data && chown argus:argus /data
VOLUME /data
USER argus
EXPOSE 8230
# CT1: zero-arg factory entry — no __main__ shim anywhere in the tree
CMD ["uvicorn", "argus.backend.app:build_app", "--factory", \
     "--host", "0.0.0.0", "--port", "8230"]
