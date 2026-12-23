# Optional zero-install localhost container for Kairos replay & dual-LLM UI.
FROM node:24-slim AS web
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/index.html web/tsconfig.json web/vite.config.ts ./
COPY web/src ./src
COPY web/public ./public
RUN npm run build

FROM rust:1.88-slim AS server
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY crates ./crates
COPY contracts ./contracts
COPY web-data ./web-data
COPY archive/reports ./archive/reports
COPY src/bin ./src/bin
RUN cargo build --release --locked --bin server

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=server /app/target/release/server /app/server
COPY --from=web /app/web/dist /app/web/dist
ENV KAIROS_HOST=0.0.0.0
ENV KAIROS_PORT=3001
EXPOSE 3001
CMD ["/app/server"]
