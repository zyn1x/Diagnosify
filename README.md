# Diagnosify

A local research workspace for exploring health check-ins, document processing and the limits of symptom-based classification. **Use synthetic data only.** This prototype has no clinical validation. It cannot diagnose disease, assess whether you are safe or recommend treatment.

![Synthetic desktop dashboard](docs/screenshots/dashboard.png)

[Landing page](docs/screenshots/landing.png) · [Mobile dashboard](docs/screenshots/mobile.png) · [Setup](docs/LOCAL_SETUP.md) · [API guide](docs/API_DOCUMENTATION.md) · [Model card](docs/MODEL_CARD.md) · [Verification report](docs/VERIFICATION.md)

## Try the symptom checker

[Direct entry](http://localhost:5173/check) supports 110 symptom fields, 113 medical history fields and nine optional measurements. Measurements are stored for trends. DDXPlus uses reported positive evidence, age and optional sex. The optional [NHAMCS comparison](docs/NHAMCS.md) uses age, 17 mapped symptom fields, seven history indicators and up to six vital measurements to estimate nine ED coding groups. See the [2022 evaluation](docs/NHAMCS_EVALUATION.md). Use an adult synthetic profile and enable research consent. Leave unknown items blank.

With sufficient evidence and no detected warning, a dedicated partial-input model can rank all 47 simulator labels. Click a result for educational information and sources. Percentages describe the model's allocation among these labels, not a person's disease risk. [Evaluation by condition](docs/PARTIAL_EVALUATION.md) covers 6,000 masked synthetic records. Only 3,325 would display a ranking. The separate complete-record model remains restricted to fixed replays.

## Try it locally

Install Docker Desktop with Linux containers and Python 3.13. From a fresh copy run the first command once. Skip it if .env already exists.

```powershell
python scripts/init_env.py
docker compose up --build
```

Open [Diagnosify](http://localhost:5173) and register with an example.invalid address and a unique password. No shared demo password is installed. Copy the verification code from the [local development mailbox](docs/LOCAL_SETUP.md#first-sign-in). Sign in, complete a synthetic adult profile and enable research in Privacy.

1. Enter a check-in, record symptoms and optional measurements, review estimates if available or answer follow-up questions and export the summary. Review the timeline and normalized measurement trends.
2. Upload a synthetic PDF or image with a line such as `Glucose 96 mg/dL 2024-01-01`. Check the source page and confirm only matching lines. The OCR worker runs locally.
3. Explore a synthetic case under Model replay after preparing a bundle. A fresh checkout explicitly reports missing inference. Case 1 of the documented run links to an attributed condition summary.
4. Browse the educational library and Indian pharmacy directory. Only reviewed entries are published. No medicine prices, product links or automated prescriptions are provided.

Startup migrates PostgreSQL, enables pgvector on initial database creation, seeds catalogues and starts the Celery worker. Use `docker compose ps` for health, `docker compose exec backend python backend/manage.py createsuperuser` for the [admin](http://localhost:5173/admin/) and `docker compose down` to stop while preserving volumes. [Swagger](http://localhost:5173/api/v1/docs/) documents the REST API.

## Architecture

```mermaid
flowchart LR
 Browser --> React
 React -->|same origin| Django
 Django --> PostgreSQL[(PostgreSQL + pgvector)]
 Django --> Redis --> Celery
 Django --> PrivateFiles
 Celery --> PrivateFiles
 Celery --> PostgreSQL
 Django -->|synthetic index| FastAPI
 OfflineTraining --> MLflow
 OfflineTraining --> Bundle --> FastAPI
 Django -. optional .-> Gemini
 Django -. optional .-> MedlinePlus
```

* React, TypeScript, Vite, Tailwind, Radix and a local shadcn-style button, React Router, TanStack Query, Hook Form, Zod, Recharts and Lucide. Session and server state stay in Query.
* Django REST Framework, PostgreSQL, pgvector, Redis, Celery, drf-spectacular and a private FastAPI service with Pydantic contracts. PyMuPDF handles digital documents. OpenCV and Tesseract handle scans.
* The offline pipeline compares logistic regression, random forest, XGBoost and CatBoost with Optuna, calibration, SHAP and local MLflow tracking. Training never runs on a prediction request.

## Configuration

|Variable|Purpose|
|---|---|
DJANGO_SECRET_KEY, POSTGRES_PASSWORD|Generated locally by scripts/init_env.py. Keep private and stable.|
GEMINI_API_KEY, GEMINI_MODEL|Optional Google Gemini key and structured-output model ID. Both required for extraction and passage selection. Enable explicit consent and submit synthetic text only.|
ENABLE_MEDLINE|Set to 1 for MedlinePlus Connect lookups. Defaults to local references.|
DB_HOST, REDIS_URL, ML_URL|Compose supplies internal hosts. Omit DB_HOST for isolated host SQLite development.|
MODEL_FILE|Optional host inference path. Compose mounts artifacts/serving read-only.|

Recreate the backend after changing provider settings. No external key is required for the main local workflows. The assistant uses LangChain splitting and pgvector cosine retrieval over a small, attributed NCI glossary. Its local hashed word vectors are lexical. Gemini can select a retrieved excerpt or decline. Patient documents are never indexed.

## Reproduce the model

Obtain the synthetic [DDXPlus release](https://doi.org/10.6084/m9.figshare.20043374.v15) by Fansi Tchango and colleagues under the release's CC-BY terms. See [dataset documentation](docs/DATASET_DOCUMENTATION.md) for the five expected files, attribution, schema differences and observed partition overlap. Datasets and model artifacts are excluded from Git.

```powershell
uv sync --locked --group training
.venv\Scripts\Activate.ps1
$env:MLFLOW_DISABLE_TELEMETRY="true"
python -m ml_training.dataset
python -m ml_training.prepare
python -m ml_training.train
python -m ml_training.audit
python -m ml_training.export
python -m ml_training.partial
python -m ml_training.partial_report
docker compose up -d --force-recreate ml
```

See the [pipeline](docs/ML_PIPELINE.md) for sample sizes, seeds, evaluation and artifact handling. The partial model and the complete replay model have separate array bundles.

## Quality checks

```powershell
uv run --locked pytest --cov=patients --cov=ml_service
uv run --locked ruff check backend ml_service ml_training scripts tests
Set-Location frontend
npm ci
npm run lint
npm test -- --coverage
npm run build
$env:PW_CHANNEL="chrome"
npm run e2e
```

Playwright needs the running Compose stack. See [testing](docs/TESTING.md) for full prerequisites and optional integration checks. The GitHub workflow runs verification only.

## Scope and next work

The local vocabulary, emergency screen, lab formats, glossary and condition library are deliberately small. Clinical review, representative validation, stronger document isolation, independently reviewed medicine data and a broader licensed corpus remain outstanding. Read the [security limitations](docs/SECURITY.md), [safety notes](docs/MEDICAL_SAFETY.md), [architecture](docs/ARCHITECTURE.md), [database design](docs/DATABASE_DESIGN.md) and [progress log](docs/PROGRESS.md) before extending the app.
