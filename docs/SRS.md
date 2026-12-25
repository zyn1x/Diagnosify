# Requirements and acceptance

Diagnosify is a local educational workspace for synthetic adult scenarios. A patient owns their records, a staff user maintains approved reference tables, and a developer runs isolated offline experiments. No component is authorized for clinical decisions.

|Capability|Acceptance check|Evidence|
|---|---|---|
Session and identity|Verify a local email code, rotate sessions, reject CSRF failures and remove owned records|test_accounts, Playwright|
Records|Retain self-reported history, units and source without inferring missing values|test_assessment, Flows|
Check-in|Safety takes priority, unknown answers block, limit questions to four|test_safety, test_followup|
Research|Fit separate complete and masked classifiers, restrict complete replay to synthetic indices and refuse malformed rankings|test_dataset, test_training, test_health, test_replay|
Reports|Validate, queue, extract, display original line and confirm specific values|test_documents, Playwright|
Education|Expose checked references, enforce publication filters and consent|test_library, test_extraction, test_rag|
Usability|Responsive keyboard-accessible controls, light and dark themes, errors and empty states|Vitest, Playwright, screenshots|

Production internet hosting, unrestricted free-text diagnosis, autonomous treatment, product purchasing, clinical threshold selection and use with real records are outside the release. See PROGRESS for evidence and gaps, ROADMAP for gates and SECURITY for operational assumptions.
