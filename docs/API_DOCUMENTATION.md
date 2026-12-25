# Local API

Open [Swagger](http://localhost:5173/api/v1/docs/) or [OpenAPI](http://localhost:5173/api/v1/schema/). All paths below are relative to /api/v1/. Use trailing slashes, JSON and same-origin credentials. Obtain a CSRF cookie from GET session/ before writes. Supply its current value as X-CSRFToken, including after login rotates the cookie. Lists use page numbers with 20 rows per response.

|Method and path|Contract|
|---|---|
GET session/|Current email, staff flag and masked token|
POST auth/register/, auth/login/|email, password|
POST auth/verify/, auth/reset/|uid, token and for reset the new password|
POST auth/forgot/, auth/logout/, auth/delete/|email, empty object or current password respectively|
GET, PATCH profile/|age, sex, height_cm, weight_kg, name and lifestyle|
GET, POST consent/|research and external_ai booleans|
CRUD history/, allergies/, medications/|Name and notes plus history category or medication current flag|
GET symptoms/?search=cough|Local demonstration code and name|
POST extract/|Explicitly submitted text, returns proposals only|
GET, POST assessments/|Findings array of symptom code and state plus optional details and vitals|
GET, POST assessments/{id}/followup/|Read next prompt or send id and answer|
GET, POST vitals/|Filter with kind, write kind, unit, value and optional measured and source|
POST measurements/|Atomic array of up to nine measurements|
GET, POST reports/|List or upload multipart field file|
GET reports/{id}/, reports/{id}/download/|Job status and lab lines or owner-only attachment|
POST reports/{id}/verify/|ids array of selected lab primary keys|
POST replay/, GET predictions/|Synthetic case integer 0–9 or historical synthetic results|
GET diseases/, diseases/{id}/references/, medicines/, pharmacies/|Catalogue entries and educational links|
POST assistant/|question, returns passage and source or refusal|
GET health/|Database round trip|

Patient resource IDs outside the session scope return 404. Common DRF failures use an error envelope with string, list or field details. Validation returns 400, permission denial 403, stale question 409, throttling 429 and unavailable providers 503. Middleware and proxy failures may return HTML. Anonymous auth requests are throttled to 20/minute per client, general requests to 100 anonymous or 300 authenticated per minute.

FastAPI is internal at ml port 8001. GET /health, /ready, /metadata. POST /infer and /explain accept only a case index. The model loads lazily. A healthy process can return 503 for readiness. Django uses a four-second HTTP timeout and validates the response with Pydantic.

```mermaid
sequenceDiagram
 participant UI
 participant Django
 participant FastAPI
 UI->>Django: Synthetic case index
 Django->>Django: Check session, CSRF, schema
 Django->>FastAPI: POST /infer
 FastAPI->>FastAPI: Read local case and coefficients
 FastAPI-->>Django: Versioned ranking or unavailable
 Django->>Django: Validate and store accepted replay
 Django-->>UI: Research result or error
```

## Direct check-in

GET symptoms/?all=1 returns the catalogue. Add &category=symptom or &category=history to select modeled groups. POST assessments/ accepts direct set to true and optional values arrays on findings. Only use advertised codes and options. A successful research_estimates response includes research.version, feature_count and 47 sorted candidates with condition and score. Other statuses withhold estimates. The older questionnaire remains available when direct is omitted. The internal POST /partial receives partial-v1 tokens, age and sex only.

The symptoms catalogue marks NHAMCS mappings with nhamcs. For eligible direct assessments include compare_nhamcs set to true to request a separate research.nhamcs snapshot. Its status is available, unavailable or unsupported. Only available responses carry nine sorted groups and the lists of used feature names. Safety exclusions prevent the call. The internal POST /nhamcs contract accepts nhamcs-ed-v1, age, mapped symptoms, positive history and normalized vitals. See [NHAMCS](NHAMCS.md).
