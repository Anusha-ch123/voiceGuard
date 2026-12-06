# Invariant evidence
These are software guarantees over validated inputs and trusted configuration. Whether an English sentence expresses a prohibited intent is an empirical question.

| ID | Property and enforcement | Regression in tests/test_voiceguard.py | Boundary |
|---|---|---|---|
| 001 | audit retains every match; review resolution cannot rewrite findings | test_resolution_preserves_result | no model adapter |
| 002 | Store.submit serializes lookup and insert under unique composite key | test_duplicate_race, test_conflict | changed body must use new ID |
| 003 | add() constructs evidence from a policy and existing turn index | test_evidence | evidence describes the match; retrieve original from source system |
| 004 | critical finding creates review in same SQLite transaction | test_transaction_rollback | acceptance occurs at commit |
| 005 | low ASR confidence, incomplete agent side, uncertain intent produce review | test_uncertainty, test_untrusted_attestation | unseen semantics may escape recognition |
| 006 | output allowlist excludes transcript and original call identifier | test_privacy | input source and hashed identifiers still require protection |
| 007 | each result embeds policy version, full configuration digest and detector version | test_policy_change, test_unknown_version | developers must increment detector version after behavior changes |
| 008 | synchronous API acknowledges after commit; caller can replay after lost reply | test_duplicate_race, test_transaction_rollback | caller owns pre-commit retry |
| 009 | core uses ordered turns, immutable input semantics, no random or remote inference | test_determinism | assumes same runtime and policy bytes after canonicalization |
| 010 | byte/turn/text limits, capped workers, processing chunks and list pages | test_size, test_batch_recovery | kernel accept backlog and benchmark latency array are separate |
| 011 | detectors check role before matching | test_speaker, test_attempt_then_violation | speaker attribution comes from upstream |
| 012 | data cannot load new definitions or call tools | test_policy_isolation | local policy editor is trusted |
| 013 | failure rolls back both review and audit, database errors map to retryable HTTP 503 | test_transaction_rollback | no durable record for unaccepted work |
| 014 | concurrent identical requests yield one logical audit | test_duplicate_race | one host, SQLite locking |
| 015 | reviews reference committed audit IDs; resolution retains audit and timestamp | test_resolution_preserves_result | reviewer identity is outside single-user prototype |
| 016 | atomic conditional transition appends a reason-coded event without changing machine findings | test_decision_trail | local operator identity is implicit |
| 017 | pending synthetic work is bounded, stop drains submitted items and failure is counted | test_simulation_stop_and_bounds, test_simulation_and_failure | job progress lives in memory; committed calls survive restart |
| 018 | an overloaded HTTP pool rejects additional work before accepting a call | test_admission_saturation | OS listen backlog precedes application admission |
| 019 | competing payloads using one identity cannot both become distinct successful audits under one version | test_simultaneous_conflict | producer must choose a new ID for a genuine new call |
