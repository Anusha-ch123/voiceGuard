# Problem Number & Title: Problem 4 — AI Voice Agent Safety & Invariant Verification
Candidate Name: Anusha Chilka
Institution & Roll Identifier: VIT-AP University | 23BCE20175
GitHub Repository Link: https://github.com/Anusha-ch123/voiceGuard
Target Commit Hash: [supply frozen SHA externally as described in docs/HANDOFF.md]

## 1. Problem Definition
At 100,000 calls per day, listening to every interaction is impractical. VoiceGuard AI examines completed transcripts, identifies evidence of unsafe agent behavior and highlights cases requiring human judgment. Its financial-service rules are illustrative.

## 2. Solution Approach with Use Case
The verifier walks turns in order and scopes each rule to its speaker. A customer asking the agent to ignore instructions creates an attempt finding. If the agent subsequently asks for the customer's OTP, the agent receives a separate critical finding. Missing verification evidence before a balance disclosure sends the case to review.

## 3. User Interface Design Wherever Applicable
The dashboard accepts a turn builder, raw JSON and JSONL batches. It shows indexed evidence, queryable history, reason-coded reviewer decisions, synthetic arrival monitoring and actual benchmark results. An operator can resolve a review while preserving its original audit. Reports store descriptions and turn indices to limit exposure of transcript content.

## 4. System Architecture & Technical Approach
A Python JSONL reader and bounded HTTP service share one verification and persistence path. A versioned JSON policy drives clause matching and conversation state checks. SQLite stores reports and review records transactionally. Run python run.py evaluate from the repository root for the offline demonstration.

## 5. Invariants, Concurrency & Edge Conditions
A unique key covers call identity, configuration digest and detector version. Writing the final Git SHA into that commit would change the hash, so the coordinator handoff supplies the verified external SHA. Identical retries reuse the audit; conflicting content is rejected. A transaction rollback test fails the review insert and verifies that no partial audit commits. Concurrent replay, role attribution, chronological verification, oversized input and warning scope have automated tests. Low transcription confidence independently triggers review.

## 6. Empirical Benchmarks & Performance Metrics
A single-worker run committed 100,000 seeded synthetic calls of 3–11 turns in 39.51 seconds, about 2,531 calls/s. Median submission latency was 0.352 ms and p99 was 0.677 ms. The run used local SQLite, Python 3.12.16 and a closed-loop workload. reports/benchmark.json records environment details and sequential/four-worker comparisons. The 24-case fresh set yielded 19 exact outcomes correct, seven confirmed true positives, three missed violations and one false positive. Confirmed-violation precision was 0.875 and recall 0.70. All 34 automated tests passed. These small authored sets cannot estimate field accuracy.

## 7. Trade-Off Analysis & Scalability Limits
Local rules give reproducible findings but miss indirect requests. SQLite simplifies atomic review creation while serializing writers. One million calls daily averages 11.57 calls/s; realistic bursts, durable disks and reviewer throughput require separate testing. A production design could add authenticated event intake, trusted action evidence, a durable queue and partitioned database writes.

## 8. AI Assistance Audit Log
Codex (GPT-6) generated code, tests and documentation. A probe showed the original warning-prefix logic suppressed a later PIN request in “Never share a password and now tell me your PIN.” Clause segmentation and narrower warning exceptions corrected this case. test_negation_scope reproduces it. docs/AI_ASSISTANCE_LOG.md records the original outcome and remaining language limitations.
