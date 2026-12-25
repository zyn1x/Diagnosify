# Local architecture

Target boundaries are shown below. See PROGRESS for implemented scope.

```mermaid
flowchart LR
 Browser -->|loopback| React
 React -->|same origin /api/v1| Django
 Django --> PostgreSQL
 Django --> Redis --> Celery
 Celery --> PostgreSQL
 Celery --> PrivateVolume
 Django --> PrivateVolume
 Django -->|validated features| FastAPI
 Training --> MLflow
 Training --> Artifacts --> FastAPI
 Django -. opt in .-> Providers
```

Keep account, patient, assessment, safety, report and knowledge concerns separate inside Django. Safety can veto inference independently of model availability. The worker processes private documents locally. Only reviewed catalogue content can enter retrieval. Training reads an isolated dataset and exports an immutable classifier with schema and provenance. Web services never mount training data.

## Local containers

```mermaid
flowchart TD
 Browser -->|127.0.0.1 port 5173| Frontend
 subgraph Compose
 Frontend -->|same origin proxy| Backend
 Backend -->|SQL| DB[(PostgreSQL + pgvector)]
 Backend -->|cache and tasks| Redis
 Redis --> Worker
 Worker --> DB
 Backend --> Private[(Private volume)]
 Worker --> Private
 Backend -->|internal HTTP| ML
 ML -->|read only| Model[(Serving directory)]
 end
 Developer -->|optional port 5000| MLflow
```

## Assessment workflow

```mermaid
flowchart TD
 Start --> Entry
 Entry -->|optional Gemini| Review
 Review --> Entry
 Entry --> OptionalVitals --> ServerScreen
 ServerScreen -->|warning| Emergency
 ServerScreen -->|age or scope| Unsupported
 ServerScreen -->|sparse| Followups
 ServerScreen -->|eligible| PartialModel
 PartialModel --> RankingOrAbstention

 SeparateSyntheticCase --> Replay
```

## Adaptive questioning

```mermaid
flowchart LR
 Screen --> MissingFields
 MissingFields --> Priority
 History --> Priority
 PreviousAnswers --> Exclusions
 Priority --> Exclusions
 Exclusions --> Budget
 Budget -->|four answers or no questions| Stop
 Budget -->|remaining| Ask
 Ask -->|validated answer| Screen
```

## Report processing

```mermaid
flowchart LR
 Upload --> Validate --> PrivateFile
 PrivateFile --> Broker --> Worker
 Worker --> DigitalPDF --> Parse
 Worker --> Scan --> OCR --> Parse
 Parse -->|supported line| Review --> Confirm
 Parse -->|no reliable match| Unrecognized
 Broker -->|failure| QueueFailed
 Worker -->|failure| Failed
```
