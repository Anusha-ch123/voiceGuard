# Initial review
The unmodified suite passed 21/21. Original measured reports are preserved in reports/baseline. The baseline benchmark contains a real 100,000-record run at 1,799.8/s and p99 0.985 ms. That historical artifact predates the upgrade.

| Area | Source inspection | Change or residual risk |
|---|---|---|
| Evidence and attribution | Rule-scoped speaker and turn references already work; no source text stored | Retain allowlisted evidence, enrich display |
| Context | Low confidence could establish identity or clear an outstanding handoff; warning exceptions cover whole clauses | Require reliable attestations, improve clause/action handling |
| Identity | Same call and version atomically deduplicated; edited repeats conflict | Preserve unique index and old hashes |
| Review | Single blind close, no decision trail | Conditional transitions, reasons and immutable events |
| History | No creation time, latency, searchable metadata or duplicate count | Add reversible-in-effect schema extensions; historical unknowns stay unknown |
| Performance | Single SQLite writer; large run excludes HTTP; Linux-only memory import | Repeat benchmark and label scope; portable benchmark command |
| Interface | Single form exposes raw output; no builder or followable evidence | Task navigation, structured reports and real job counters |
| Safety boundary | Loopback plus Host/Origin checks; trusted local processes can mutate data | Same operator boundary, allowlisted resolution reasons |
| Reproducibility | Offline Python works; Docker and browser validation previously unavailable | Clean extraction and independent smoke checks |
| Submission | Real remote and final SHA missing | Candidate handoff required |
