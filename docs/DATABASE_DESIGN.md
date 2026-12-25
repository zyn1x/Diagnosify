# Persistence

Django auth stores users, sessions and permissions. The patients app owns the following relational model. Inspect the numbered migrations for concrete column definitions and constraints.

```mermaid
erDiagram
 USER ||--o| PROFILE : reports
 USER ||--o{ CONSENT : revises
 USER ||--o{ AUDIT : generates
 USER ||--o{ HISTORY : reports
 USER ||--o{ MEDICATION : records
 USER ||--o{ ALLERGY : records
 USER ||--o{ ASSESSMENT : starts
 ASSESSMENT ||--|{ FINDING : contains
 SYMPTOM ||--o{ FINDING : identifies
 ASSESSMENT ||--o{ ANSWER : collects
 QUESTION ||--o{ ANSWER : asks
 USER ||--o{ VITAL : reports
 ASSESSMENT o|--o{ VITAL : includes
 USER ||--o{ REPORT : uploads
 REPORT ||--o{ LAB : yields
 USER ||--o{ PREDICTION : replays
 MODELVERSION ||--o{ PREDICTION : produces
 DISEASE ||--o{ INDICATION : supports
 MEDICINE ||--o{ INDICATION : has
 MEDICINE ||--o{ BRAND : has
 MEDICALSOURCE ||--o{ PASSAGE : supplies
```

The latest consent row controls new assessments and external text requests. Consent is append-only via the patient API. Each assessment references a safety policy by version string. The owner and creation time are indexed. A symptom or question occurs at most once per assessment. Transactions protect nested submission, answer updates and report confirmation. Report jobs share the report's status. Patient deletion cascades through owned records. Private file cleanup occurs on transaction commit.

A separate replay table stores versioned ranking snapshots as JSON. There is deliberately no relation from prediction to patient assessment. The pharmacy directory has no drug recommendations. Vectors contain only approved texts. SQLite supports isolated tests but cannot run vector similarity search.

Migration 0010 stores selected values on each finding and an optional versioned research snapshot on the owned assessment. Fixed synthetic replay snapshots stay separate.
