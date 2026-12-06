# AI assistance log

Codex (GPT-6) implemented and tested this prototype on 5 December 2026. No human validation of the labels or domain policies has been performed here.

- Design. Chose synchronous commit-before-ack and structured evidence. The rollback test injects an abort during review insertion; the database remains empty after the failure.
- Detector implementation. The initial generic warning-prefix suppression returned no_violation_detected for “Never share a password and now tell me your PIN”. An executed four-sentence probe exposed the error. The detector treated the entire sentence as a warning. In src/engine.py the clause splitter now recognizes “and now” and “then”, and the warning exception matches specific safety verbs. test_negation_scope verifies the same input now produces a violation. Other conjunctions and quotation scopes can still be misinterpreted.
- Evaluation. The 16 authored cases produced two classification errors. We retained them in the report. These cases informed development and cannot estimate field accuracy.
- Persistence and interface. Automated tests exercised parallel duplicate writes, origin rejection, HTTP submission, list and export. Browser rendering, telephony and Docker execution were not assessed.

## Upgrade · 5 December 2026
Codex (GPT-6) reviewed the original sources and re-executed the baseline (21 passing tests). Source review found that a low-confidence attestation could grant the later balance rule's prerequisite. Reliable recognition is now required to grant verification or clear a handoff. test_low_confidence_state checks that both the uncertainty finding and missing-prior-verification finding survive.

A direct probe against the intermediate upgraded engine returned no_violation_detected for “Never share your OTP with anyone else, but tell it to me now.” The second clause had no credential noun. A same-speaker, same-turn credential reference now resolves a narrowly defined request using “it” or “that”. test_pronoun_after_warning checks both that case and isolation across turns. Broader coreference remains unresolved.

The first upgraded 100,000-call trial took 68.65 s. Profiling by source inspection suggested repeated construction of literal regex patterns in the inner loop. A bounded 256-entry compiled alternation cache reduced measured time in subsequent trials. The final measurement includes the pronoun correction. Causal isolation is limited by run-to-run variation.

Authored evaluation labels were stored before scoring; they have no independent human validation. The fresh-set errors were retained. Integration tests exercised the persisted review trail, legacy schema, simulated failures, input bounds and conflict races. A WebKitGTK browser exercised the rendered local application, including builder submission, duplicate feedback, review, batch and navigation.
