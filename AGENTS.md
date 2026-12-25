# Working on Diagnosify

Read docs/PROGRESS.md and docs/ROADMAP.md before edits. Keep changes local. Never publish, commit, install system services or provision cloud infrastructure. Use synthetic inputs for development. Never include secrets, raw data, model binaries, uploads or private logs in patches, test output or build contexts.

Django owns sessions, permissions, safety and persistence. Scope every patient query to its owner before lookup. Use typed service boundaries, DRF serializers and atomic state transitions. FastAPI consumes only versioned features. Keep fitting offline. Treat absent, unknown and unasked as distinct. Fail closed on missing dependencies and incomplete safety checks. Never invent medical facts or connect providers by default.

Use small typed React components, accessible labels and semantic controls. Keep remote state in Query. Use same-origin requests with CSRF tokens. Run Ruff format/check, pytest, frontend lint, type checks, tests and build after relevant edits. Test denial and failure paths alongside success. Check migrations and exercise Compose before claiming integration. Record evidence, changed components, decisions and open risks in docs/PROGRESS.md each phase. Keep tests offline and isolate any live opt-ins.
