## 1. Rule

- [ ] 1.1 `scoring.py`: a function returning offender ids (unanswerable, not abstained, `faithful` false). Tests: answered unfaithful unanswerable is an offender; refused, faithful and answerable questions are not.

## 2. Known failures

- [ ] 2.1 `evals/known_failures.yaml` with docx q31 → #143; a loader that stops with an error naming the entry when `issue` is missing or not a positive integer; classification into new, listed and stale over the questions evaluated in this run (D3). Tests: missing issue stops; listed offender; new offender; stale entry; a listed question not evaluated (sample skipped it, connector not run) is not stale.

## 3. Runner

- [ ] 3.1 `runner.py`: load the list before any connector runs; a `new` offender makes the connector FAIL and the exit code 1; the console names new, listed and stale ids; the summary gains `unfaithful_unanswerable` and `failed_rule` (D4). Tests on the `test_runner.py` fakes.

## 4. Quality panel

- [ ] 4.1 Backend field + card line: `features/quality/service.py` passes `failed_rule` through when it is a known code (D5); `api.ts` types it as a closed union with a `Record` of lines; `ConnectorCard.tsx` shows a failing status, not "Below bar", when no metric fails, plus the rule's line (D6). Tests: backend old summary loads unchanged and unknown code is dropped; `api.test.ts` parses `failed_rule`; card tests for the rule-only case and for an unknown code (dropped by the API) showing the fallback line "Failed: see the eval summary".

## 5. Docs

- [ ] 5.1 `evals/README.md`: the rule, the known-failures file and its fields, the stale report, and "remove the entry when its issue closes". `mkdocs build --strict`, `check_links.py`.
