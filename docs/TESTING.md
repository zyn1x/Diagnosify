# Test guide

Run from the root after generating .env and installing dependencies. These commands use a locally activated Python environment. Default pytest uses a disposable SQLite database. Leave DB_HOST and provider keys unset. No downloads are required for tests after installation. Never test with a real address or patient record.

```powershell
uv sync --locked --group training
.venv\Scripts\Activate.ps1
ruff check backend ml_service ml_training scripts tests
ruff format --check backend ml_service ml_training scripts tests
python backend/manage.py makemigrations --check --dry-run
python backend/manage.py spectacular --validate --fail-on-warn --file .cache/schema.yml
python -m pytest -q --cov=patients --cov=ml_service --cov-fail-under=80
python -m pytest tests/test_dataset.py tests/test_training.py tests/test_health.py
python -m pytest tests/test_accounts.py tests/test_assessment.py tests/test_followup.py tests/test_documents.py tests/test_replay.py
docker compose up -d --build --wait
Set-Location frontend
npm ci
npm run lint
npm test -- --coverage --coverage.thresholds.lines=80
npm run build
$env:PW_CHANNEL="chrome"
npm run e2e
```

Use installed Chrome on Windows or omit PW_CHANNEL and provision Chromium with npx playwright install chromium. The Playwright journey requires the Compose project and Docker CLI. It registers random example.invalid accounts, reads only their verification codes from the development mailbox, exercises synthetic data, verifies private downloads and deletes its accounts on success. Failed runs can leave synthetic rows and development mail. Set WITH_MODEL=1 only with the documented local linear bundle and its reference cases. CAPTURE=1 writes screenshots in docs/screenshots. The default clean CI run permits explicit unavailable replay.

Backend coverage counts patients and ml_service including migrations. Frontend coverage uses V8 on modules exercised by Vitest. Coverage is not clinical validation. The CI workflow builds and tests without deploying. Run training separately using ML_PIPELINE. The offline provider tests use mocks. Live checks require explicit local configuration and network access, and may incur provider charges.
Optional live smoke tests use python -m pytest tests/live_providers.py with LIVE_MEDLINE=1 or LIVE_GEMINI=1. The latter requires GEMINI_API_KEY and GEMINI_MODEL in .env. These opt-ins are separate from normal CI.

## Live Gemini browser checks

These opt-in Playwright cases run against the real Compose backend. They use disposable accounts, synthetic symptom text and an educational question. They consume Gemini quota and may incur charges. From frontend with the stack running and Gemini configured, run in PowerShell:

```powershell
$env:PW_CHANNEL="chrome"
$env:LIVE_GEMINI="1"
try { npm run e2e -- --grep "Live Gemini" } finally { Remove-Item Env:LIVE_GEMINI }
```

The symptom test verifies negation, confirmation, persistence and follow-ups. The assistant test verifies the displayed passage and NCI biopsy citation. Normal runs skip both cases.
