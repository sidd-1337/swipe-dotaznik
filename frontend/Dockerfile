# Stage 1 — build
FROM node:20-alpine AS builder
WORKDIR /app

ARG API_URL
ENV API_URL=$API_URL

COPY package.json package-lock.json* ./
RUN npm ci

COPY . .
RUN npm run build

# Stage 2 — production runner
FROM node:20-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production

COPY --from=builder /app/package.json ./
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/messages ./messages

CMD ["sh", "-c", "node_modules/.bin/next start -p ${PORT:-3000}"]
