# Nyora

Nyora is a free, read-only research site for Supreme Court Reports judgments. It helps law students and researchers find relevant cases, inspect source passages, compare authorities, and follow later citations. It does not give legal advice or call an LLM at search time.

The supplied collection contains 12,162 cases: a core tier and older landmark cases. Treatment is counted only from judgments inside this collection. See [About Nyora](frontend/src/App.tsx) for the limits and label definitions.

## Run locally with the fixture

Requirements: Python 3.12+, Node 20+, npm, and Docker Compose. From the repository root, run one command:

```powershell
.\scripts\run-fixture.ps1
```

On Linux or macOS, run `bash scripts/run-fixture.sh`. Both scripts generate the small invented fixture and start the frontend, API, and Caddy at <http://localhost:8080>. The fixture is ignored by Git and can be regenerated safely.

For a non-container development loop, install dependencies once:

```powershell
python -m pip install -e "backend[test]"
python backend/tests/fixtures/make_fixture_db.py
python -m uvicorn app.main:app --app-dir backend --reload
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

The Vite client uses `http://127.0.0.1:8000` by default to match Uvicorn’s local bind address; set `VITE_API_BASE` to use another API address.

## Run against the supplied data

The checked-out data bundle is in `database/`. Start the API with semantic matching disabled (or set `SEMANTIC=auto` where the model can be downloaded):

```powershell
$env:NYORA_DATA_DIR = "database"
$env:SEMANTIC = "off"
python -m uvicorn app.main:app --app-dir backend
```

The SQLite database opens with `mode=ro&immutable=1`; the app memory-maps the float16 vectors. For a hosted bundle, create `data/MANIFEST.json` with `python scripts/make_manifest.py --data-dir data`, zip the files in `data/`, and configure `NYORA_DATA_URL` to the archive URL. The API downloads and verifies the archive when required files are missing.

## Checks

```powershell
python backend/tests/fixtures/make_fixture_db.py
python -m pytest backend/tests
ruff check backend
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
npm run test:e2e
```

`scripts/check-palette.py` checks authored frontend source for prohibited colors. The Vitest suite checks contrast, highlight offsets, treatment labels, and URL compare state. The Playwright suite drives the fixture-backed views and runs axe checks. See [deployment](deploy/DEPLOY.md), [architecture](docs/ARCHITECTURE.md), and [QA status](QA.md).

