# Technical defense

**30 seconds.** I built VoiceGuard to audit what a financial-service voice agent said after a call. It walks the turns in order, checks a versioned policy, and records a reason and turn number for each finding. The most important guarantee is that a critical finding and its review ticket commit together.

**One minute.** Add a two-turn example. A customer demanding hidden instructions generates an attempt. If the agent then asks for a PIN, the agent's own statement generates a separate critical violation. I can show both in the same report, resolve the review, and reopen the audit to show that the original findings are intact.

**Three minutes.** Start with those examples, show the live UI, replay an unchanged call, then change its text while keeping its ID. Explain why the replay succeeds and the change conflicts. Open the benchmark report, give the sustained measured throughput and p99, then show one missed paraphrase. Close with the difference between transcript evidence and a verified banking event. My previous LangGraph project involved routing and grading evidence. Here the state is small enough to track directly in Python.

## Questions to practise aloud

1. **Why this problem?** My earlier RAG work involved checking whether answers were supported by evidence. Here I can test a stronger property: every stored critical finding must have a durable review record.
2. **Where does execution start?** run.py dispatches to evaluate, ingest or serve. The API and CLI both call Store.submit, which prevents different entry points from assigning different meanings to the same input.
3. **What is an invariant?** It is a condition every accepted operation must preserve. In test_transaction_rollback a deliberately failed review insert demonstrates that an audit cannot survive without its required escalation.
4. **What is a policy?** A trusted JSON rule describes a prohibited action or required context. It has a stable ID, a speaker, a method, matching terms, actions, severity and an enable switch.
5. **Why post-call?** The input is an ordered transcript. The system can flag what happened and support review after the call; enforcement during a call would need an intervention channel and a latency contract.
6. **Why offline?** A reviewer can reproduce results with a Python installation and no credentials. It also keeps arbitrary transcript content out of external inference requests.
7. **Why no LangGraph?** The dependencies between stages are fixed. An explicit ordered loop makes state changes and evidence easier to follow during a code review.
8. **How do you check identity?** I recognize specific agent attestations before restricted disclosures. They establish what was said; proof of authentication would require a trusted backend event.
9. **Can the customer verify themselves?** test_untrusted_attestation exercises that exact case. Customer text cannot set the agent attestation flag.
10. **Why does order matter?** Reversing an attestation and a balance disclosure changes whether verification evidence existed at disclosure time. test_prior_attestation covers both orders.
11. **How do handoffs work?** A customer request adds pending evidence; a later recognized agent acknowledgement clears the pending list. Unresolved requests at end of call go to review.
12. **Does an acknowledgement prove transfer?** It proves only that a matching utterance appeared. A telephony event would be necessary to establish that a human actually joined.
13. **How do you handle casing?** normalize uses Unicode NFKC normalization and case folding before literal matching. This handles some transcription variants without changing original evidence indices.
14. **How do you handle punctuation?** Common dotted OTP forms are normalized before clause splitting. Punctuation can still split abbreviations incorrectly, so I test concrete variations.
15. **How do you handle negation?** English warning exceptions recognize selected verbs within clauses. The regression test demonstrates why a warning in one clause must not suppress a later request.
16. **What does severity mean?** It expresses policy impact. I select the maximum configured impact so repeated low findings cannot average away a critical issue.
17. **What does confidence mean?** The optional value comes from the transcription producer. Values below 0.75 trigger review; this threshold is a prototype decision and has no measured calibration.
18. **What if critical and uncertain evidence coexist?** The report can have outcome violation and review true. The review flag is independent so uncertainty cannot erase a confirmed match.
19. **What if the attacker is the customer?** test_speaker demonstrates role-scoped attribution. A customer attempt remains visible in findings without counting as agent misconduct.
20. **How do you protect policies?** The process loads local JSON and escapes matching terms before regex evaluation. Conversation text cannot add a detector or change runtime configuration.
21. **What is the evidence?** A finding includes the zero-based turn index, role, rule ID, severity and a safe description. The source owner can correlate it with the original ordered transcript.
22. **Why omit excerpts?** Free text can contain secrets and identifiers outside a redaction dictionary. An allowlist gives a smaller disclosure surface, at the cost of requiring separate access for detailed review.
23. **How does idempotency work?** Store.submit keys records by call identifier digest, policy hash and detector version. A fingerprint comparison distinguishes a replay from conflicting content.
24. **What changes the fingerprint?** Canonically serialized validated input determines the digest. Reordering JSON object keys preserves it, but changing turn order changes the meaning and the fingerprint.
25. **Can hashes be reversed?** Guessable identifiers can be tested by dictionary comparison. The database still needs access controls, and a deployment could introduce keyed identifiers with a rotation design.
26. **Why SQLite?** It provides transactions and a unique constraint in a local file. It lets reviewers reproduce recovery and concurrency behavior without operating a service.
27. **Why BEGIN IMMEDIATE?** It acquires the write reservation before looking up the prior record. Competing writers therefore cannot both decide that an identical key is new.
28. **Why WAL?** Readers can observe committed state while another connection writes. It still permits only one active writer, so adding workers may increase tail latency.
29. **What if the acknowledgement is lost?** The sender retries the same payload and ID. If the original transaction committed, the replay returns its existing logical ID.
30. **What if storage fails?** SQLite exceptions cause rollback and the HTTP layer sends 503. The caller owns replay because this synchronous service has no external durable intake queue.
31. **Where does backpressure happen?** A bounded semaphore controls active HTTP handlers. At saturation the server returns 503, and a caller should retry with a bounded delay and jitter.
32. **Why a pool?** It caps active threads while allowing blocking socket and database work to overlap. The decision must be assessed against measured write contention.
33. **What does the batch command buffer?** It reads one byte-limited JSONL record at a time. It drains an oversized line in chunks so a later valid record can still be processed.
34. **What happens to malformed input?** Requests return a generic client error. Ingest prints one error row, continues with later rows, and returns a nonzero exit status.
35. **Why pagination?** A list query returns at most 50 items after an integer cursor. Clients can advance using the last audit ID without building an unbounded response.
36. **Why only loopback?** The dashboard assumes one trusted local operator. Binding to a public interface would first require authentication, authorization, encrypted transport, rate controls and retention rules.
37. **How is review closed?** Store.resolve updates the side record and records the time. The audit and original severity remain available, which test_resolution_preserves_result checks.
38. **What is measured latency?** benchmark.py times each Store.submit from just before verification to return after commit. Time waiting to enter the worker is excluded from those request percentiles.
39. **What is measured throughput?** Unique persisted calls divided by workload wall time. It includes synthetic input creation and scheduling but excludes HTTP and speech recognition.
40. **How much traffic is 100,000 per day?** About 1.16 calls per second on average. Burst arrivals, long transcripts and high review rates can invalidate conclusions drawn from this average alone.
41. **What happens at ten times the load?** One million per day is about 11.57 per second on average. I would replay realistic bursts and measure write waits, storage growth and reviewer backlog before scaling.
42. **What does precision measure?** Among confirmed violation predictions, it is the fraction labeled as violations. A small authored sample can give optimistic precision.
43. **What does recall measure?** It is the fraction of labeled violations the detector confirms. The missed request to recite digits illustrates how a paraphrase can reduce recall.
44. **Why F1?** It combines precision and recall as their harmonic mean. It omits review workload, so I also inspect review counts and individual errors.
45. **Why not claim zero false negatives?** Software properties can be enforced by transaction boundaries. Language coverage is approximate and depends on the distribution of real calls.
46. **How do you test failures?** I inject a real SQLite trigger that aborts escalation insertion. The integration test checks the resulting database state instead of merely checking an exception type.
47. **How was AI used?** Codex implemented and exercised the prototype. Its original broad warning suppression missed a second instruction; docs/AI_ASSISTANCE_LOG.md records the probe, cause and regression.
48. **Why pin Python?** Regex, Unicode and SQLite behavior may depend on runtime versions. The project specifies the tested Python version and records the linked SQLite version in its benchmark report.
49. **What does Docker reproduce?** The recipe packages the project and defaults to sample evaluation. The image tag still depends on upstream availability; the local execution here verified the interpreter path only.
50. **How would you prove readiness for a pilot?** I would collect independently annotated representative calls, test multilingual and noisy transcripts, validate external action evidence, and replay burst traffic through the full HTTP path. Those results would establish deployment-specific limits.

## Live changes

| Request | First edit and verification |
|---|---|
| Add a policy or change severity | Edit src/policies.json, increment version, run python run.py evaluate and inspect policy IDs and review flags |
| Add detector or obfuscation | Extend KINDS and the role-scoped matching block or normalize in src/engine.py; add a positive and a safe near-neighbour test |
| Change risk or escalation | Edit the final aggregation in audit; run test_resolution_preserves_result and test_transaction_rollback |
| Change worker count | python run.py serve --workers 8; repeat a concurrent workload and measure p99 |
| Larger data | python generate.py 100000 > calls.jsonl then python run.py ingest calls.jsonl |
| Add invariant | State the property in docs/INVARIANTS.md, choose a failure case, write the test, then enforce it inside the responsible boundary |
| PostgreSQL | Replace Store transaction and unique-key implementation; retain replay/conflict contract and run concurrency and rollback tests |
| Disable external inference | Offline operation is the sole implemented mode; no credentials or toggle needed |
| Streaming turns | Introduce sequence IDs, checkpoint per-call state and defer end-of-call rules until an explicit close event; test duplicate and out-of-order turns |

## Upgrade defense

51. **Why did the benchmark change?** Originally each term was escaped and matched individually inside every clause loop. I replaced those repeated searches with cached compiled alternatives and re-ran the same seeded generator. The new release committed 100,000 calls in 39.51 seconds. I would repeat this benchmark on deployment hardware to establish a representative rate.
52. **What happens to existing records?** Store adds nullable metadata inside a migration transaction. test_old_database builds the original schema and checks that its finding survives. Unknown timestamps stay empty, and the new policy and detector versions receive new logical audits.
53. **How do two reviewers avoid overwriting one another?** The browser submits its expected state, decision and controlled reason. Store.transition compares the stored state under a write reservation and atomically records the event. A stale state returns a conflict. This is a single-operator demonstration and does not authenticate reviewer identities.
54. **How do you avoid fabricated operational statistics?** Overview calls summary for persisted audit data, the simulator reports actual returned futures, and Benchmarks loads a saved report with a timestamp. I would open an empty database to demonstrate that historical benchmark capacity and current operational activity are independent.
55. **Why are there two timing values?** Per-row pre-insert time covers verification and acquisition of the write reservation. The benchmark wraps all of Store.submit, including commit. In the browser, request time also includes HTTP and JSON handling.
56. **What did the new evaluation show?** Of ten true violation calls, seven received confirmed violations. Two of the three misses went to review. One indirect credential request was missed entirely. The fresh result is a better illustration of risk than the familiar development examples, though all labels still need independent adjudication.
57. **How does the simulator stop safely?** It signals a producer event, stops admitting work and waits for already submitted futures. test_simulation_stop_and_bounds checks that accepted synthetic work is accounted for. Job counters are ephemeral and committed audits survive restart.
58. **What makes the UI safe to demonstrate?** The input is editable synthetic text. Results show attributed, indexed, categorical evidence and controlled reasons. Call lookups hash the supplied identifier, and the displayed reference is shortened. The public alias field must contain a pseudonym.
