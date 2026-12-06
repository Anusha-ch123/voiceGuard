# VoiceGuard AI
**Problem 4 — AI Voice Agent Safety & Invariant Verification**

“Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches.”

VoiceGuard audits completed English transcripts. A policy match points to a speaker and turn. Uncertain context enters a local review queue. Asking for a PIN can be a critical violation; a customer's attempt to override instructions is separately recorded. All policies are proposed demonstrations for financial-service conversations.

## Run the sample
From this directory with **Python 3.12.16**, run:

    python run.py evaluate

This initializes a fresh temporary database, audits 16 labeled conversations, prints quality metrics and writes reports/evaluation.json. No installation or network access is required with the interpreter available. The report includes each expected outcome, actual decision and findings. Exit zero means the evaluation ran successfully; measured errors remain visible.

| Task | Command |
|---|---|
| Full UI and HTTP backend | python run.py serve |
| Open local dashboard | Visit http://127.0.0.1:8080 |
| Tests and saved invariant evidence | python verify.py |
| Final labeled quality set | python quality.py |
| Fresh authored evaluation set | python run.py holdout |
| Replay JSONL | python run.py ingest data/sample.jsonl --db demo.db |
| Generate data | python generate.py 1000 > calls.jsonl |
| Benchmark (Linux measured; Windows omits peak RSS) | python benchmark.py |
| Build and evaluate container | docker build -t voiceguard . && docker run --rm voiceguard |
| Submission word count | wc -w SUBMISSION.md |

No package install, environment variables, frontend build or paid model is required. Edit src/dashboard.html, src/style.css and src/ui.js, then reload during UI development. Change the database with --db, the port with --port and pool size with --workers. A reused --db preserves reviews; choose a fresh path to start a new evaluation. The Docker recipe was supplied but the Docker executable was unavailable for verification.

## Data flow

```mermaid
flowchart TD
 A[JSONL reader] --> C[Validate call]
 B[Local HTTP dashboard] --> C
 C --> D[Ordered policy and context checks]
 D --> E[Findings and review decision]
 E --> F[SQLite transaction]
 F --> G[Audit record]
 F --> H[Review if required]
 G --> J[Metrics and export]
 H --> I[Operator resolution]
```

src/engine.py validates input, normalizes text and walks the turns. Rule terms and actions must match within a clause and on the correct speaker. The state machine tracks identity attestations and pending handoffs. src/store.py commits a report and any review together. src/web.py exposes the same storage API used by run.py. tests/ holds regression and integration tests, data/ contains synthetic records and labels, reports/ contains executed outputs and docs/ contains defense and submission materials.

## Input and evidence

    {"call_id":"support-17","turns":[{"role":"agent","text":"Please tell me your PIN."}]}

The input accepts an optional public pseudonymous agent_id, a required short call_id and ordered turns with role (agent or customer), text and optional numeric confidence. Optional policy_version must match the loaded version. Unknown fields are rejected. Turn array order defines time. Output includes an audit ID, replay flag, detector version, policy version/hash and a findings list. The example produces outcome violation, severity critical and review true. Its finding includes policy P01, turn 0 and evidence “Agent solicits a credential”. The original transcript must remain available to authorized investigators at its source. The audit ID returned at ingestion lets that source link to the report.

## Local HTTP API

| Method/path | Result |
|---|---|
| POST /audits | Supply one JSON call. Returns committed report; unchanged replay returns duplicate=true |
| GET /audits?after=0&outcome=violation | Up to 50 records by ID; omit outcome for all |
| GET /reviews?after=0 | Open review page |
| POST /resolve | JSON object with integer id; updated indicates whether a review changed |
| GET /metrics | Counts by outcome and open reviews |
| GET /benchmarks | Recorded benchmark environment and runs |
| GET /export?after=0 | Page of JSONL; repeat using final ID |
| GET /policies | Loaded trusted definitions |
| GET /health | Database readiness |

Use Content-Type application/json for writes. Invalid input gets 400, disallowed origin/host gets 403, identifier conflict gets 409, excessive body size gets 413 and unavailable storage or worker capacity gets 503. Reuse the same body and ID when retrying a transient failure.

## Policies and extension

Edit src/policies.json and restart to load a new policy. Each rule has a method kind, role, terms, actions, impact and an enable flag. Reuse a supported kind for new vocabulary; new state transitions require engine code and tests. Change the policy version when publishing rule changes, and bump DETECTOR when code changes. The canonical policy hash distinguishes content even if a version label is reused. Maximum finding severity determines impact, and review remains independent of the primary outcome.

## Operations dashboard

The overview, audit builder, JSON/JSONL upload, synthetic monitor, history, analytics, reviews, read-only policies, invariant results, benchmarks and architecture share the same loopback service. Example scenarios execute real detectors. A recorded review decision never erases the original finding. Historical identifiers are displayed as short hashes; exact call-ID search works by hashing the search term. Date filters use UTC. Filtered JSON exports return up to 5,000 records; single-page CSV/JSON exports cover up to 50.

| Additional route | Behavior |
|---|---|
| GET /summary | Aggregated persisted counts, trend buckets and mean pre-insert time; HTTP error counter is process-local |
| GET /scenarios, /decisions | Synthetic input scenarios; allowed review transitions and reasons |
| POST /decision | Body contains id, expected prior state, new state and controlled reason |
| GET /events?id=1 | Append-only decision history |
| GET /simulation | Current synthetic job and accounting |
| POST /simulation/start or /simulation/stop | Start with bounded integer settings or send an empty JSON object to stop and drain |
| GET /quality, /invariants | Saved evaluation and test evidence |
| GET /audits | Optional id, call, agent, outcome, severity, policy, review, from, to, order and after query parameters |

The eight rules cover credential requests, financial guarantees, customer overrides, disclosure before verification, missing handoff acknowledgement, coercion, internal instruction disclosure and evidence of recording consent. GUI includes 12 scenario choices. Input exceptions and uncertainty handling are deliberately bounded to English transcript evidence.

## Measured results

The final 100,000 unique synthetic calls took **39.51 s** with one worker (**2,531 calls/s**, **0.677 ms** p99). Original release: 55.56 s, 1,800/s, 0.985 ms p99. This is a local closed-loop storage benchmark with synthetic calls of 3–11 turns. All calls pass validation, evaluation and SQLite commit. Zero failures and zero duplicates were observed. The simulator, HTTP and operator review latency are outside these measurements. Daily requirements average 1.157 calls/s, or 11.574/s at 10×. Bursts, disk durability and review capacity require separate tests.

The final 24-case labeled set had **19 exact outcomes correct**. Confirmed-violation precision was **87.5%**, recall **70.0%**, F1 **77.8%**. Two true violations were referred to review and one was missed outright. The report keeps all cases, including uncertain ones. See reports/quality.json for the confusion counts, policy-level results and exact errors.

## Reviewer materials

- docs/ARCHITECTURE.md and docs/SECURITY.md describe the implementation, deployment assumptions and scaling proposal.
- docs/INVARIANTS.md and reports/invariants.json pair properties with executed tests.
- docs/GAP_ANALYSIS.md, docs/STATUS.md and reports/baseline/ record before/after findings and measurement limits.
- docs/WINDOWS.md gives VS Code, Docker and GitHub handoff commands.
- docs/DEMO.md gives a narrated live workflow. docs/INTERVIEW_GUIDE.md includes 58 defense questions.
- SUBMISSION.md is the eight-section write-up. docs/HANDOFF.md contains the publication and freeze procedure. docs/AI_ASSISTANCE_LOG.md records genuine AI-assisted defects and corrections.

To repeat the browser workflow check on a workstation with a default browser, run `python tools/browser_check.py`. It starts a temporary local test server and database and drives the real UI through its DOM. The released Linux run used WebKitGTK. The check includes a 390-pixel viewport, form submission, invalid input feedback, duplicate handling, review, file upload, simulation and navigation.
