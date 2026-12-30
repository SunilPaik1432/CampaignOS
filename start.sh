#!/bin/bash
set -eu
python -m uvicorn main:app --port 18763 --host 127.0.0.1 &
api=$!
node node_modules/next/dist/bin/next start -H 0.0.0.0 -p "${PORT:-3000}" &
web=$!
trap 'kill "$web" "$api" 2>/dev/null || true' EXIT TERM INT
wait -n
