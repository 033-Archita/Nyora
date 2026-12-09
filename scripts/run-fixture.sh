#!/usr/bin/env bash
set -euo pipefail
python backend/tests/fixtures/make_fixture_db.py
NYORA_DATA_HOST=../backend/tests/fixtures/data DOMAIN=:80 HTTP_PORT=8080 HTTPS_PORT=8443 SEMANTIC=off \
  docker compose --env-file .env.example -f deploy/docker-compose.yml up --build
