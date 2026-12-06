# Processing and trust boundaries

The local operator controls Python, the filesystem and the policy file. An upstream source supplies untrusted transcript content and speaker labels. SQLite holds immutable automated findings and mutable review status. There is no remote inference or telephony control.

```mermaid
flowchart TD
  A[JSONL stream] --> V[Validate and normalize]
  B[HTTP admission pool] --> V
  S[Synthetic producer] --> W[Bounded pending futures]
  W --> V
  V --> E[Role and clause matching]
  E --> F[Ordered context and evidence]
  F --> T[SQLite transaction]
  T --> R[Audit and optional review]
  R --> D[Dashboard and export]
  R --> J[Reviewer decision and event]
```

## Commit and recovery

```mermaid
sequenceDiagram
 participant C as Caller
 participant E as Store
 participant DB as SQLite
 C->>E: Submit completed transcript
 E->>E: Validate and evaluate
 E->>DB: Begin immediate and lookup versioned identity
 alt Same content
 DB-->>E: Existing audit ID
 E->>DB: Count replay and commit
 else Changed content
 E->>DB: Roll back
 E-->>C: Conflict
 else New identity
 E->>DB: Insert audit and required review plus event
 E->>DB: Commit atomically
 end
```

After a successful commit, the caller receives the report. On a lost acknowledgement it can replay the same input. Pre-commit work is unaccepted and the caller owns retry. An error during escalation insert rolls back the audit too. Server errors are counted in process memory. A failed storage write cannot reliably log its own failure into that same database.

## Schema and compatibility

```mermaid
erDiagram
 AUDITS ||--o| REVIEWS : escalates
 AUDITS ||--o{ EVENTS : records
 AUDITS {
   int id PK
   text call_key
   text fingerprint
   text policy
   text detector
   text report
 }
 REVIEWS {
   int audit_id PK
   text state
   text resolved_at
 }
 EVENTS {
   int id PK
   int audit_id FK
   text state
   text reason
 }
```

Migration adds nullable creation time, public agent alias, pre-insert duration and replay count. Unknown legacy times and missing decision histories remain unknown. Original values cannot be reconstructed. Full SHA-256 identifier digests remain private to storage; operators can search by the original supplied ID and see a shortened reference. The display reference is unsuitable as a uniqueness key.

## Concurrency and scale

The HTTP pool rejects requests when all its permits are taken. The simulator has a separate pool with at most twice its worker count in outstanding futures. Its polling metrics include running and queued tasks under “in flight”. The browser batch streams input with one outstanding record request. Both API users and synthetic workers use Store.submit. CLI ingestion is sequential. SQLite serializes commits, and analytics scan JSON findings on demand. For 10× volume, measure service time and queue depth under peak arrival rates. Proposed components include a durable input broker with replay offsets, independently scalable consumers, PostgreSQL with matching uniqueness constraints, and preaggregated analytics. Human review capacity must be measured separately.
