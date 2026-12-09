# Development notes (reference draft; personalize before submitting)

- A bounded deterministic policy engine makes deadlines, actions and approvals reproducible. The optional model is advisory and cannot override those rules. Policy exceptions are explicit; future policy changes require reviewed changes and regression tests.
- The export has 300 rows, 280 open rows and five exact open duplicates, yielding 275 unique open lines. Negative billed amounts are credits. Two unknown CARCs need senior-biller review. Untrusted document and note instructions are not authoritative.
- The data README requires manager approval strictly above $500. The assistant never approves or posts a write-off. Modifier corrections require documentation verification.
- Three action-label disagreements appear to contradict the documented policy; retain policy behavior and request senior-biller adjudication.
- With another day: complete input schema validation, stronger policy-version governance, authentication, audit trails, and independent adjudicated evaluation. Evaluate actual LLM provider behavior and latency.
- AI usage: ChatGPT helped inspect the files, draft the initial code, split modules, add tests and run deterministic evaluation. The first duplicate-ID rejection did not handle identical export duplicates; the revised implementation deduplicates those and rejects conflicting records. Optional model tests use mocked responses, not a live model. The submitter should add their own review, actual model experiment (if used), and changes to this draft.
