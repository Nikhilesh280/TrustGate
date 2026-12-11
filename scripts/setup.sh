#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 scripts/configure.py
docker compose up --build -d --wait
echo 'Open http://localhost:8000. Local reviewer credentials are in .env.'
