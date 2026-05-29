# ── Build stage ──────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

# ── Runtime stage ─────────────────────────────────────────────────
FROM node:20-alpine AS runner

WORKDIR /app

COPY package*.json ./
RUN npm ci --omit=dev

# Install Docker CLI
RUN apk add --no-cache docker-cli

COPY --from=builder /app/dist ./dist

EXPOSE 3000

CMD ["node", "dist/main"]