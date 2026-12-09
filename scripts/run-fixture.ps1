$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
python backend/tests/fixtures/make_fixture_db.py
$env:NYORA_DATA_HOST = '../backend/tests/fixtures/data'
$env:DOMAIN = ':80'
$env:HTTP_PORT = '8080'
$env:HTTPS_PORT = '8443'
$env:SEMANTIC = 'off'
docker compose --env-file .env.example -f deploy/docker-compose.yml up --build
