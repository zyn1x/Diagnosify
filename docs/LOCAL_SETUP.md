# Local development

Use Python 3.13 and Docker Desktop Linux containers. Run `python scripts/init_env.py` once from the root. The script refuses to overwrite existing secrets. Run `docker compose up --build` then open http://localhost:5173. Use `docker compose exec backend python backend/manage.py createsuperuser` for local administration. Stop with `docker compose down` to keep named volumes.

For host development run `uv sync --locked`, activate .venv, run `python backend/manage.py migrate` and `python backend/manage.py runserver`. Without DB_HOST Django uses SQLite for isolated development. Run `uvicorn ml_service.main:app --port 8001` separately. In frontend use Node 22.15+, npm ci and npm run dev. Use Compose for the worker and PostgreSQL features.

## First sign-in

Register an example.invalid address and a unique password. Read the most recent local mail privately with the command below. Use the numeric user ID, dot and token together. The files contain private credentials. Never paste them into logs or issue reports.

```powershell
docker compose exec backend python -c "from pathlib import Path; print(max(Path('private/mail').glob('*.log'),key=lambda p:p.stat().st_mtime).read_text())"
```

Open Profile, add a synthetic age over 18, then enable local research in Privacy. The seed creates no accounts and no passwords. For host development read the newest file under private/mail. Run python backend/manage.py seed after migrating. SQLite does not support assistant retrieval.

## Operations

```powershell
docker compose ps
docker compose exec backend python backend/manage.py migrate
docker compose exec backend python backend/manage.py seed
docker compose exec worker celery -A config inspect ping
docker compose up -d worker
docker compose --profile tracking up -d mlflow
```

The optional tracking profile exposes MLflow metadata on loopback port 5000. Use the host UI in ML_PIPELINE for artifact paths recorded on Windows. Stop the optional profile with docker compose --profile tracking down. Rebuild after source edits. Recreate the ML container after replacing a bundle. Startup applies migrations and idempotent public seeds. Existing database credentials persist with the database volume. Keep .env private and do not regenerate it for an existing database.

The management entry point adds the monorepo root to the import path. For standalone Celery on Windows, use Compose. For manual model replay set $env:MODEL_FILE="$PWD\artifacts\serving\model.npz" before starting Uvicorn. For worker execution in a Linux development environment with Redis and Tesseract available, run celery -A config worker --concurrency=1 with the same database, broker URL and private storage as Django.
