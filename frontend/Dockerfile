# =============================================================
#  DZ.IT - React front-end image
#  Multi-stage build:
#    1. node:20 alpine compiles the TypeScript + bundles
#       static assets via Vite
#    2. nginx:alpine serves the built `dist/` folder
#  Final image ~ 25 MB.
# =============================================================

# ─── Stage 1: build ──────────────────────────────────────────
FROM node:20-alpine AS build

WORKDIR /app

# Copy lockfile first so the npm-install layer caches across
# unrelated source changes (same trick as the backend's
# requirements.txt). Lockfile gives reproducible installs.
COPY package.json package-lock.json* ./
RUN npm ci --no-audit --no-fund

# Now copy the rest of the source. The earlier `npm ci` layer
# is reused when ONLY source files change.
COPY . .

# The dashboard talks to the backend container by service
# name on the Docker network. ARG/ENV pair lets you override
# at build time:  docker build --build-arg VITE_API_URL=...
ARG VITE_API_URL=http://localhost:8000/api
ARG VITE_USE_MOCK=false
ENV VITE_API_URL=$VITE_API_URL \
    VITE_USE_MOCK=$VITE_USE_MOCK

RUN npm run build

# ─── Stage 2: serve ──────────────────────────────────────────
FROM nginx:1.27-alpine AS runtime

# Replace the default nginx config with our SPA-friendly one
# (try_files for React Router, gzip, cache headers).
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy ONLY the build artefacts from the build stage. Node,
# node_modules, source files — none of it ends up in the
# final image.
COPY --from=build /app/dist /usr/share/nginx/html

# nginx already runs as a non-root worker process inside the
# image; the master process needs root to bind to port 80,
# which is fine because the container's root != host's root.

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD wget -qO- http://localhost/ >/dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]
