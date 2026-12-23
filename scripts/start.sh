#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

if [ ! -f "web/dist/index.html" ]; then
  if [ ! -d "web/node_modules" ]; then
    npm --prefix web ci
  fi
  npm --prefix web run build
fi

exec cargo run --locked --bin server
