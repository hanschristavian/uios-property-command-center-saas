# Pinned to a Debian bookworm slim variant for reproducible local builds.
FROM node:22-bookworm-slim

WORKDIR /app/apps/web

COPY apps/web/package.json apps/web/package-lock.json* ./
RUN npm ci

COPY apps/web ./
CMD ["npm", "run", "dev", "--", "--hostname", "0.0.0.0", "--port", "3000"]
