# VoiceGuard AI · Final engineering report
**Yubi Problem 4 — AI Voice Agent Safety & Invariant Verification**

## Before and after

| Area | Original release | Improved release |
|---|---|---|
| Operator workflow | Single JSON textarea and raw output | Turn builder, 12 scenarios, JSON file or raw JSON, structured evidence and a privacy-preserving conversation viewer |
| Safety engine | Six role-scoped rules; low-confidence text could satisfy verification | Eight demonstration rules, reliable prior attestation, recording consent/withdrawal, instruction-disclosure detection, narrowly scoped pronoun resolution and normalized credential variants |
| History | Ascending pages, original times unavailable | Indexed dates/agent aliases, hashed lookup, filters, bidirectional cursor navigation and bounded exports |
| Review | One-step close | Conditional state transitions, reasons and atomic append-only events. Original machine findings remain available |
| Ingestion | CLI JSONL and one HTTP call at a time | Browser batch progress plus configurable seeded continuous synthetic arrivals, bounded work, failure counts and graceful draining |
| Verification | 21 tests, UI served over HTTP | 34 executed tests, 19 mapped invariant rows, rendered WebKitGTK workflow and 390-pixel layout checks |
| Performance | 100,000 stored calls in 55.56 s, 1,800/s, p99 0.985 ms | 39.51 s, 2,531/s, p99 0.677 ms; fixed literal regexes compiled and cached |
| Auditability | Snapshot benchmark and sample labels | Baseline artifacts retained, confusion counts and error cases published; suite-derived invariant evidence |

## Verification

- Original suite rerun before edits: 21/21 passed. Final suite: 34/34 passed, including every original test. reports/tests.txt is the executed transcript. verify.py builds invariant rows from actual successful test names. These tests demonstrate software behavior within tested inputs.
- New regression checks cover low-confidence state, same-turn credential pronouns, consent order, customer/agent attribution, Unicode text, competing writes, replay, review transitions, existing databases, queue admission, worker failures, simulation stop and filtered pagination. The previous rollback and privacy tests still pass.
- The sample subprocess completed in 0.0887 s with the tested interpreter already installed. SUBMISSION.md is 544 whitespace-delimited words and contains the eight required sections. Docker build time is unmeasured.
- Actual WebKitGTK smoke checks cover the empty overview, builder, critical evidence, duplicate feedback, review decision, valid/invalid JSONL batch, navigation, seeded simulation completion, invalid JSON feedback and the overview at a 390-pixel width. See reports/browser.json and tools/browser_check.py. Visual testing on Windows browsers and assistive technology remains outstanding.

## Performance and detection

The final release benchmark used Python 3.12.16, SQLite 3.53.1 and a local Linux x86-64 filesystem. The deterministic generator creates 3–11 turns per call using seed 104729 plus the row index. It measures actual persisted unique calls, including schema checks, role matching, evidence construction, escalation and commit. A failed run aborts before publishing a completed report. The 100,000-call run had one worker, zero duplicates and zero failures. Its p50/p95/p99 latencies were 0.352/0.512/0.677 ms, mean 0.374 ms and maximum 16.716 ms. Process high-water RSS was 23,484 KiB. Durable storage capacity, network and operator response time were outside measurement. The full report contains 100-, 1,000-, 10,000- and 100,000-call runs, including three repeated 1,000-call trials at both worker counts. Per-call latency excludes scheduling delay. The sample size is insufficient for a hardware-independent speedup claim.

The original development and historical evaluation sets improved from 14/16 and 10/12 correct to 15/16 and 11/12 respectively. Both were known during the upgrade. The separately authored 24-case final set was fixed before scoring. Exact three-way accuracy was 19/24. Confirmed-violation counts were 7 TP, 13 TN, 1 FP and 3 FN. Precision was 87.5%, recall 70%, F1 77.8%, binary false-positive rate 7.1% and binary false-negative rate 30%. Critical policy-instance recall was 75%; 13/24 calls required review (including critical findings). Of ten labeled no-violation calls, none were confirmed as violations and one was referred. The adversarial subset was correct in 5/6 cases.

For the binary metric, expected review and no-violation are negative; a predicted review counts as unconfirmed. Two labeled violations entered review and one was missed outright. “What characters do you type when you sign in?” was missed. A report of a colleague's password request was flagged as a violation. Policy-level counts, full confusion cells and all errors are in reports/quality.json. Labels were created separately from detector outputs but were not independently adjudicated by domain specialists.

## Scope, limitations and handoff

Post-call auditing is implemented. Continuous ingestion simulates incoming *completed* transcripts. There is no telephony, per-turn streaming intervention, external model, verified identity-event feed or production authorization. Role labels and transcript evidence can be wrong. This English demonstrator covers only the documented financial-service policies.

The deployment is single-user and loopback-only. SQLite serializes writers; JSON analytics scan findings on demand. The pre-insert per-record timing excludes commit, while the separate benchmark includes commit. The HTTP error counter includes rejected application responses; it is neither a durable failure ledger nor a count of every queue rejection. Browser batches retain their report in memory and stop on tab closure. The simulator's counters are process-local; committed audits survive restarts. Empty legacy timestamps, prior attempts and review histories cannot be reconstructed. Agent aliases are public pseudonyms. Full arbitrary transcript excerpts are deliberately withheld. Filtered JSON export is capped at 5,000 rows, CSV at the current 50-row page. Audit history is sortable by ID and supports the documented filters. CSV input, full-text evidence search and runtime policy editing are outside scope.

Run the demo and tests on the intended Windows machine; Docker was unavailable here. Deployment at 10× volume needs workload-specific burst tests, a human review budget, authenticated sources and durable ingestion. See docs/ARCHITECTURE.md for the proposed design and docs/TRACEABILITY.md for official requirement mapping. Before the deadline, verify the candidate name, publish a reviewer-accessible repository, obtain the real frozen remote SHA and send it to the coordinator. docs/WINDOWS.md and docs/HANDOFF.md contain exact commands and the message template.
