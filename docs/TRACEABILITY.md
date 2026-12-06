# Official challenge acceptance matrix

| Requirement | Implementation | Evidence and documentation | Status |
|---|---|---|---|
| Problem 4, continuous auditing, 100,000 daily calls | src/engine.py, src/simulation.py, src/store.py | test_simulation_and_failure; reports/benchmark.json; docs/ARCHITECTURE.md | Post-call pipeline measured on 100,000 unique local synthetic calls; production workload unverified |
| Root layout and maintainability | README.md, SUBMISSION.md, Dockerfile, src/, tests/ | docs/STATUS.md, docs/GAP_ANALYSIS.md | Present |
| Single-command routine under three minutes | run.py evaluate | reports/sample-timing.txt; README.md | Verified locally with preinstalled Python |
| Strict dependency pinning | .python-version, Dockerfile, requirements.txt | Python 3.12.16; no external application libraries or frontend build | Python verified; Docker build unverified |
| Empirical invariant verification | src/engine.py, src/store.py, verify.py | docs/INVARIANTS.md, reports/invariants.json, tests/ | 19 mapped properties exercised |
| Dynamic inputs and adversarial generalization | src/engine.py, src/policies.json, quality.py | data/final-evaluation.json; reports/quality.json; test_pronoun_after_warning | Qualified evidence; known misses and false positive |
| Quantitative depth | benchmark.py, quality.py | fresh measurements, original artifacts in reports/baseline/, docs/STATUS.md | Verified for stated scope |
| Technical defense | docs/INTERVIEW_GUIDE.md, docs/DEMO.md | 58 questions, live changes, operator workflow | Prepared |
| Mandatory AI defect and audit trail | docs/AI_ASSISTANCE_LOG.md | test_negation_scope, test_low_confidence_state, test_pronoun_after_warning | Executed regressions |
| Eight-section write-up ≤800 words | SUBMISSION.md | word count verified at 544 | Content prepared; real URL and SHA pending |
| Freeze by Sunday 5:00 PM IST; coordinator submission | docs/HANDOFF.md, docs/WINDOWS.md | git rev-parse HEAD, remote comparison, reviewer access check | Candidate action required |
