## Applicability

Not an answer-quality change (triage decision): retrieval, the answer prompt, the model and the judge are unchanged, so `plumbline-eval` is not run. The new question-writing prompt is measured instead by the job's own `kept / generated` share.

## Measure

- **Samples, faked model** (in the test suite): every stored question for the sample documents is answered with citations, not refused.
- **One real run** on the reference M1 with the baseline chat and embedding models: index the samples, let the job finish, and record `{documents, generated, kept}` and the kept share per document in `verification.md`.

## Pass rule

No gate on the share. The run must finish `succeeded`, store at most 3 questions per document, and every stored question must pass the retrieval check by construction. A share below one in three is reported as a finding for a prompt follow-up, not a failure.
