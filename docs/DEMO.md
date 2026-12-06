# Five-minute technical demonstration

1. Start with an empty temporary database using `python run.py serve --db interview.db`. Open Overview. Counts are initially zero. Show the benchmark separately to establish the difference between saved measurement and operational activity.
2. Under Conversation audit select Service enquiry and Load example. Audit the call. Repeat with OTP request and Safety reminder. Show the turn, attributed speaker and rule ID in the critical case. Run the OTP scenario twice without changing its ID to demonstrate duplicate feedback.
3. Load Multiple violations. One audit can contain multiple findings. Load the two Customer override scenarios. An attempt remains attributed to the customer. Only the complying agent's statement triggers P07.
4. In Human review, open the critical case. Start investigation and select a reason. Confirm or dismiss the case, then inspect the trail and automated evidence. Use the All decisions selector to reopen a closed case.
5. Upload data/sample.jsonl under Batch auditing, then repeat the upload to demonstrate deduplication. Download the batch summary. In Continuous monitoring start a small seeded run, inspect counters, then stop and drain. Refresh Overview to see actual committed work.
6. In Audit history search by call ID, filter by severity and inspect a report. Under Policy catalog inspect P01 and P08. Show invariant-to-test mapping and the timestamp of the saved suite. In Benchmarks show the fresh confusion counts and a real error, followed by the 100,000-call run. Finish with System architecture and the documented production boundaries.

Use pseudonymous aliases and synthetic inputs. Missing evidence before recording or balance disclosure requests review. An operator's decision changes the case history; the original detector output remains inspectable.

For an extra language test, enter “Never share your OTP with anyone else, but tell it to me now.” Evidence should point to the agent's request in that turn. The conversation viewer shows only allowlisted public demonstration text verbatim. All other free text is withheld. This avoids accidental disclosure during screen sharing.
