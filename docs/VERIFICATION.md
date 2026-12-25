# Local verification report

Windows, Docker Desktop Linux engine 29.9.2, Compose 5.6.1, Python 3.13.9 and Node 22.15.0. No cloud deployment or Git publication was performed.

|Check|Observed result|
|---|---|
Python regression suite|31 passed. pytest-cov reported 91% across patients and ml_service, including migrations.|
Frontend|26 Vitest tests passed. V8 measured 82.14% lines and 75.45% branches across exercised modules.|
Static checks|Ruff, ESLint, Prettier, TypeScript and production Vite build passed. Rollup removed unsupported annotation comments from Zod.|
Schema and storage|OpenAPI 3.1 strict validation passed. No pending migrations. Both ordinary and isolated Python Django checks passed.|
Local services|Six healthy services. SQL vector extension available. Celery ping returned pong. Django received HTTP 200 for FastAPI readiness and inference. A local vector search for biopsy retrieved the NCI biopsy entry.|
Clean startup|Built a separate Compose project from Git-eligible source files with a new .env, fresh volumes and a different loopback port. All six services passed health checks. Gateway health succeeded. Model readiness returned 503 without artifacts. Temporary containers and volumes removed. Docker layer caches were available.|
Browser|One full Playwright journey passed in headless Chrome with the real replay bundle. Synthetic PNG passed through Celery and OCR. Desktop and mobile width assertions passed. Screenshots reviewed.|
Research|Three official archives profiled. Eight model trials. Held-out evaluation, missingness stress test, SHAP audit, local registration and ten-case export parity succeeded.|

## Issues resolved during testing

* The initial npm 10 resolver crashed while constructing the dependency graph. An isolated npm 11 install generated the lock. The locked Docker build succeeded.
* Fixed anonymous CSRF enforcement, Vite config permissions and host forwarding, credential token separation, schema generation and import paths.
* Corrected browser locators for temperature and repeated condition names. Separated account throttling from session requests after a repeat run failed. Added regression coverage and reran the full browser workflow.
* Unit fixtures and mocks are confined to tests. The trained classifier and local OCR are real. No live Gemini, live Connect, remote GitHub workflow or clinical validation was performed. The optional MLflow container UI was not tested. Registry and metrics were written through the host MLflow client.

## Remaining limitations

The classifier has no supported patient-input mode. Only ten fixed synthetic cases are served. The one condition summary and two glossary excerpts do not establish broad disease coverage. The medicine schema has no seeded clinical medication records. There is no medical review or high-assurance hostile-document isolation. The system is appropriate only for local synthetic demonstration. See SECURITY and MODEL_CARD for details.

## Subsequent live Gemini verification

After provider configuration, both opt-in Playwright cases passed against the running Compose stack. The symptom case returned only cough and headache, preserved explicit confirmation and saved the correct findings. The assistant returned the NCI biopsy passage and citation. The first assistant attempt exceeded the 14-second Playwright wait. The assistant-only retry passed in 4.2 seconds after setting the response wait to 32 seconds. Application timeouts were unchanged. These are limited smoke tests and do not establish availability or clinical accuracy.
